// Isolated Windows SAPI worker. Offsets are native PCM bytes, not estimated time.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <sapi.h>
#include <sapiddk.h>
#include <wrl/implements.h>
#include <wrl/client.h>
#include <algorithm>
#include <array>
#include <cstdlib>
#include <cwchar>
#include <filesystem>
#include <fstream>
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>

using Microsoft::WRL::ComPtr;

static void check(HRESULT hr) {
    if (FAILED(hr)) throw std::runtime_error("Windows speech operation failed");
}

struct ComApartment {
    ComApartment() { check(CoInitializeEx(nullptr, COINIT_MULTITHREADED)); }
    ~ComApartment() { CoUninitialize(); }
};

static std::wstring read_text(const wchar_t* path) {
    std::ifstream in(std::filesystem::path(path), std::ios::binary | std::ios::ate);
    const auto size = in.tellg();
    if (!in || size <= 0 || size > 16000) throw std::runtime_error("Invalid input size");
    std::string bytes(static_cast<size_t>(size), '\0');
    in.seekg(0);
    if (!in.read(bytes.data(), static_cast<std::streamsize>(size))) throw std::runtime_error("Read failed");
    if (bytes.compare(0, 3, "\xef\xbb\xbf") == 0) bytes.erase(0, 3);
    if (bytes.empty() || bytes.find('\0') != std::string::npos) throw std::runtime_error("Invalid input");
    const int length = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, bytes.data(), static_cast<int>(bytes.size()), nullptr, 0);
    if (length <= 0 || length > 6000) throw std::runtime_error("Invalid text");
    std::wstring result(length, L'\0');
    if (MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, bytes.data(), static_cast<int>(bytes.size()), result.data(), length) != length)
        throw std::runtime_error("Invalid UTF-8");
    return result;
}

// ISpVoice can discard queued events when its destination is a file.
// Receive the engine's PCM and visemes together before any format conversion.
class SpeechSite final : public Microsoft::WRL::RuntimeClass<
    Microsoft::WRL::RuntimeClassFlags<Microsoft::WRL::ClassicCom>,
    Microsoft::WRL::ChainInterfaces<ISpTTSEngineSite, ISpEventSink>> {
    ComPtr<ISpStream> stream_;
    ULONG remaining_;
    bool collect_;
    HRESULT write_result_ = S_OK;
public:
    using Event = std::pair<ULONGLONG, unsigned>;
    std::array<Event, 4096> events{};
    size_t count = 0;

    SpeechSite(ISpStream* stream, ULONG limit, bool english)
        : stream_(stream), remaining_(limit), collect_(english) {}

    HRESULT write_result() const { return write_result_; }

    HRESULT STDMETHODCALLTYPE GetEventInterest(ULONGLONG* interest) override {
        if (!interest) return E_POINTER;
        *interest = collect_ ? SPFEI(SPEI_VISEME) : 0;
        return S_OK;
    }

    HRESULT STDMETHODCALLTYPE AddEvents(const SPEVENT* batch, ULONG length) override {
        if (length && !batch) return E_POINTER;
        // The engine owns batch. Copy only numeric visemes, never event payloads.
        for (ULONG i = 0; i < length && collect_; ++i) {
            const auto& event = batch[i];
            if (event.eEventId != SPEI_VISEME) continue;
            if (count == events.size() || event.elParamType != SPET_LPARAM_IS_UNDEFINED) {
                collect_ = false;
                count = 0; // Keep speech but reject the entire partial timeline.
                break;
            }
            events[count++] = {event.ullAudioStreamOffset, LOWORD(event.lParam)};
        }
        return S_OK;
    }

    HRESULT STDMETHODCALLTYPE Write(const void* bytes, ULONG size, ULONG* written) override {
        if (written) *written = 0;
        if (FAILED(write_result_)) return write_result_;
        if (size > remaining_) return write_result_ = STG_E_MEDIUMFULL;
        ULONG actual = 0;
        write_result_ = stream_->Write(bytes, size, &actual);
        if (FAILED(write_result_)) return write_result_;
        if (actual != size) return write_result_ = STG_E_WRITEFAULT;
        remaining_ -= actual;
        if (written) *written = actual;
        return S_OK;
    }

    DWORD STDMETHODCALLTYPE GetActions() override {
        return FAILED(write_result_) ? SPVES_ABORT : SPVES_CONTINUE;
    }
    HRESULT STDMETHODCALLTYPE GetRate(long* rate) override {
        if (!rate) return E_POINTER;
        *rate = 0; // Rate adjustment is already in the text fragment.
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetVolume(USHORT* volume) override {
        if (!volume) return E_POINTER;
        *volume = 100;
        return S_OK;
    }
    HRESULT STDMETHODCALLTYPE GetSkipInfo(SPVSKIPTYPE*, long*) override { return E_NOTIMPL; }
    HRESULT STDMETHODCALLTYPE CompleteSkip(long) override { return E_NOTIMPL; }
};

static void synthesize(ISpVoice* voice, const std::wstring& text, long rate,
                       const wchar_t* wav_path, std::ostream& output) {
    ComPtr<ISpObjectToken> token;
    check(voice->GetVoice(token.GetAddressOf()));
    ComPtr<ISpDataKey> attributes;
    check(token->OpenKey(L"Attributes", attributes.GetAddressOf()));
    LPWSTR language = nullptr;
    check(attributes->GetStringValue(L"Language", &language));
    if (!language) throw std::runtime_error("Missing voice language");
    const auto lang = static_cast<LANGID>(std::wcstoul(language, nullptr, 16));
    CoTaskMemFree(language);
    // Other voices still produce audio, with amplitude-driven animation.
    const bool english = PRIMARYLANGID(lang) == LANG_ENGLISH;

    ComPtr<ISpTTSEngine> engine;
    check(token->CreateInstance(nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(engine.GetAddressOf())));
    GUID format_id{};
    WAVEFORMATEX* native = nullptr;
    check(engine->GetOutputFormat(nullptr, nullptr, &format_id, &native));
    std::unique_ptr<WAVEFORMATEX, decltype(&CoTaskMemFree)> format(native, CoTaskMemFree);
    if (!native || format_id != SPDFID_WaveFormatEx || native->wFormatTag != WAVE_FORMAT_PCM ||
        native->nChannels != 1 || native->wBitsPerSample != 16 || native->nBlockAlign != 2 ||
        native->nSamplesPerSec < 8000 || native->nSamplesPerSec > 48000 ||
        native->nAvgBytesPerSec != native->nSamplesPerSec * native->nBlockAlign)
        throw std::runtime_error("Unsupported native PCM");

    ComPtr<ISpStream> stream;
    check(CoCreateInstance(CLSID_SpStream, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(stream.GetAddressOf())));
    check(stream->BindToFile(wav_path, SPFM_CREATE_ALWAYS, &format_id, native, 0));
    auto site = Microsoft::WRL::Make<SpeechSite>(stream.Get(), native->nAvgBytesPerSec * 180UL, english);
    if (!site) throw std::bad_alloc();
    SPVTEXTFRAG fragment{};
    fragment.State.eAction = SPVA_Speak;
    fragment.State.LangID = lang;
    fragment.State.Volume = 100;
    fragment.State.RateAdj = std::clamp((rate - 165L) / 15L, -10L, 10L);
    fragment.pTextStart = text.c_str();
    fragment.ulTextLen = static_cast<ULONG>(text.size());
    check(engine->Speak(SPF_IS_NOT_XML, format_id, native, &fragment, site.Get()));
    check(site->write_result());
    check(stream->Close());
    for (size_t i = 0; i < site->count; ++i) {
        const auto& event = site->events[i];
        output << event.first << ',' << event.second << '\n';
    }
}

int wmain(int argc, wchar_t** argv) {
    if (argc != 5) return 2;
    try {
        wchar_t* end = nullptr;
        const long rate = std::wcstol(argv[4], &end, 10);
        if (!end || *end || rate < 100 || rate > 300) return 2;
        const auto text = read_text(argv[1]);
        ComApartment apartment;
        ComPtr<ISpVoice> voice;
        check(CoCreateInstance(CLSID_SpVoice, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(voice.GetAddressOf())));
        std::ofstream poses(std::filesystem::path(argv[3]), std::ios::binary | std::ios::trunc);
        if (!poses) return 3;
        synthesize(voice.Get(), text, rate, argv[2], poses);
        poses.close();
        return poses ? 0 : 3;
    } catch (...) {
        return 1;
    }
}

// Isolated Windows SAPI worker. Offsets are native PCM bytes, not estimated time.
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <sapi.h>
#include <wrl/client.h>
#include <algorithm>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>
#include <utility>
#include <cstdlib>
#include <cwchar>
#include <stdexcept>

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

static bool english_voice(ISpVoice* voice) {
    ComPtr<ISpObjectToken> token;
    ComPtr<ISpDataKey> attributes;
    LPWSTR lang = nullptr;
    if (FAILED(voice->GetVoice(token.GetAddressOf())) || !token.Get() ||
        FAILED(token->OpenKey(L"Attributes", attributes.GetAddressOf())) || !attributes.Get() ||
        FAILED(attributes->GetStringValue(L"Language", &lang)) || !lang) return false;
    const unsigned long language = std::wcstoul(lang, nullptr, 16);
    CoTaskMemFree(lang);
    return PRIMARYLANGID(language) == LANG_ENGLISH;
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
        ComPtr<ISpStream> stream;
        check(CoCreateInstance(CLSID_SpVoice, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(voice.GetAddressOf())));
        check(CoCreateInstance(CLSID_SpStream, nullptr, CLSCTX_INPROC_SERVER, IID_PPV_ARGS(stream.GetAddressOf())));
        WAVEFORMATEX format{};
        format.wFormatTag = WAVE_FORMAT_PCM;
        format.nChannels = 1;
        format.nSamplesPerSec = 22050;
        format.wBitsPerSample = 16;
        format.nBlockAlign = 2;
        format.nAvgBytesPerSec = format.nSamplesPerSec * format.nBlockAlign;
        check(stream->BindToFile(argv[2], SPFM_CREATE_ALWAYS, &SPDFID_WaveFormatEx, &format, nullptr));
        // Keep the file format fixed, and consume the offsets SAPI publishes for this output stream.
        check(voice->SetOutput(stream.Get(), FALSE));
        check(voice->SetRate(std::clamp(static_cast<long>((rate - 165) / 15), -10L, 10L)));
        const bool timed = english_voice(voice.Get());
        if (timed) {
            check(voice->SetNotifyWin32Event());
            check(voice->SetInterest(SPFEI(SPEI_VISEME), SPFEI(SPEI_VISEME)));
        }
        ULONG stream_number = 0;
        check(voice->Speak(text.c_str(), SPF_IS_NOT_XML, &stream_number));
        std::vector<std::pair<ULONGLONG, unsigned>> events;
        if (timed) {
            SPEVENT event{};
            ULONG fetched = 0;
            while (true) {
                check(voice->GetEvents(1, &event, &fetched));
                if (!fetched) break;
                if (event.eEventId != SPEI_VISEME || event.ulStreamNum != stream_number || event.elParamType != SPET_LPARAM_IS_UNDEFINED) {
                    // A viseme event is numeric; no other event types were requested.
                    if (event.elParamType == SPET_LPARAM_IS_TOKEN || event.elParamType == SPET_LPARAM_IS_OBJECT) {
                        if (event.lParam) reinterpret_cast<IUnknown*>(event.lParam)->Release();
                    } else if (event.elParamType == SPET_LPARAM_IS_POINTER || event.elParamType == SPET_LPARAM_IS_STRING) {
                        CoTaskMemFree(reinterpret_cast<void*>(event.lParam));
                    }
                    // The SDK also permits SPET_LPARAM_IS_UNDEFINED for numeric events;
                    // do not accept anything requiring cleanup as a numeric viseme.
                    if (event.eEventId != SPEI_VISEME || event.ulStreamNum != stream_number ||
                        (event.elParamType != SPET_LPARAM_IS_UNDEFINED)) throw std::runtime_error("Unexpected event type");
                }
                if (events.size() >= 4096) throw std::runtime_error("Event limit");
                events.emplace_back(event.ullAudioStreamOffset, LOWORD(event.lParam));
            }
        }
        voice.Reset();
        check(stream->Close());
        stream.Reset();
        std::ofstream poses(std::filesystem::path(argv[3]), std::ios::binary | std::ios::trunc);
        if (!poses) return 3;
        for (const auto& event : events) poses << event.first << ',' << event.second << '\n';
        return poses ? 0 : 3;
    } catch (...) {
        return 1;
    }
}

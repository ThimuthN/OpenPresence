// Private x64 pipe worker for the pinned llama.cpp build. No listener or prompt files.
#include <windows.h>
#include <fcntl.h>
#include <io.h>
#include <cstdio>
#include <cstdint>
#include <cstring>
#include <vector>
#include "llama.h"

template<class T> T required(HMODULE dll, const char* name) {
    auto address = GetProcAddress(dll, name);
    if (!address) { fprintf(stderr, "Missing %s\n", name); exit(2); }
    return reinterpret_cast<T>(address);
}
#define BIND(lib, fn) auto fn = required<decltype(&::fn)>(lib, #fn)

static bool packet(const char* data, uint32_t n) {
    return fwrite(&n, sizeof(n), 1, stdout) == 1 &&
           (!n || fwrite(data, 1, n, stdout) == n) && fflush(stdout) == 0;
}

// Requests are serialized. Only a zero-length reset can arrive during decode.
// Leave it in the pipe until the normal end frame and context clear are complete.
static bool reset_pending() {
    DWORD available = 0;
    return PeekNamedPipe(GetStdHandle(STD_INPUT_HANDLE), nullptr, 0, nullptr, &available, nullptr)
        && available >= sizeof(uint32_t);
}

int main(int argc, char** argv) {
    if (argc != 2 || (strcmp(argv[1], "cpu") && strcmp(argv[1], "gpu"))) return 1;
    _setmode(_fileno(stdin), _O_BINARY);
    // Keep the reset header visible to PeekNamedPipe even for very short prompts.
    if (setvbuf(stdin, nullptr, _IONBF, 0)) return 1;
    _setmode(_fileno(stdout), _O_BINARY);
    // The parent verifies the runtime directory and sets it as the working directory.
    SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32 | LOAD_LIBRARY_SEARCH_USER_DIRS);
    wchar_t cwd[32768];
    DWORD count = GetCurrentDirectoryW(32768, cwd);
    if (!count || count >= 32768 || !AddDllDirectory(cwd)) return 2;
    HMODULE gg = LoadLibraryW(L"ggml.dll");
    HMODULE ll = LoadLibraryW(L"llama.dll");
    if (!gg || !ll) return 2;
    BIND(gg, ggml_backend_load_all_from_path);
    BIND(ll, llama_backend_init);
    BIND(ll, llama_model_default_params);
    BIND(ll, llama_model_load_from_file);
    BIND(ll, llama_model_get_vocab);
    BIND(ll, llama_context_default_params);
    BIND(ll, llama_init_from_model);
    BIND(ll, llama_get_memory);
    BIND(ll, llama_memory_clear);
    BIND(ll, llama_tokenize);
    BIND(ll, llama_batch_get_one);
    BIND(ll, llama_decode);
    BIND(ll, llama_sampler_init_greedy);
    BIND(ll, llama_sampler_sample);
    BIND(ll, llama_sampler_free);
    BIND(ll, llama_vocab_is_eog);
    BIND(ll, llama_token_to_piece);
    ggml_backend_load_all_from_path(".");
    llama_backend_init();
    auto mp = llama_model_default_params();
    mp.n_gpu_layers = !strcmp(argv[1], "gpu") ? -1 : 0;
    // Map verified weights for GPU upload. The CPU path still reads the
    // whole model eagerly so later tokens do not fault in weights from USB.
    mp.load_mode = mp.n_gpu_layers ? LLAMA_LOAD_MODE_MMAP : LLAMA_LOAD_MODE_NONE;
    auto model = llama_model_load_from_file("qwen.gguf", mp);
    if (!model) return 3;
    auto vocab = llama_model_get_vocab(model);
    auto cp = llama_context_default_params();
    cp.n_ctx = 4096;
    cp.n_batch = 512;
    cp.n_threads = cp.n_threads_batch = 5;
    cp.offload_kqv = cp.op_offload = mp.n_gpu_layers != 0;
    auto ctx = llama_init_from_model(model, cp);
    if (!ctx) return 4;
    // A single token only primes decode. Also compile the batched prompt path.
    std::vector<llama_token> batch(256, 42);
    if (llama_decode(ctx, llama_batch_get_one(batch.data(), int(batch.size())))) return 5;
    llama_token warm = 42;
    if (llama_decode(ctx, llama_batch_get_one(&warm, 1))) return 5;
    llama_memory_clear(llama_get_memory(ctx), true);
    if (!packet("ready-v3", 8)) return 6;
    uint32_t length;
    while (fread(&length, sizeof(length), 1, stdin) == 1) {
        if (!length) {
            if (!packet("reset", 5)) return 7;
            continue;
        }
        if (length > 16384) return 7;
        std::vector<char> input(length);
        if (fread(input.data(), 1, length, stdin) != length) return 7;
        std::vector<llama_token> tokens(length + 2);
        int n = llama_tokenize(vocab, input.data(), length, tokens.data(), int(tokens.size()), false, true);
        if (n < 1) return 8;
        // Long UTF-8 prompts often fit the existing context. Reserve all output tokens.
        if (length > 3584) {
            if (n > 4096 - 384) {
                if (!packet("overflow", 8)) return 8;
                continue;
            }
            if (!packet("fit", 3)) return 8;
        }
        auto sampler = llama_sampler_init_greedy();
        for (int i = 0; i < n && !reset_pending(); i += 512) {
            if (llama_decode(ctx, llama_batch_get_one(tokens.data()+i, (n-i < 512 ? n-i : 512)))) return 9;
        }
        for (int i = 0; i < 384 && !reset_pending(); ++i) {
            auto token = llama_sampler_sample(sampler, ctx, -1);
            if (llama_vocab_is_eog(vocab, token)) break;
            char piece[4096];
            int size = llama_token_to_piece(vocab, token, piece, sizeof(piece), 0, false);
            if (size < 0 || (size && !packet(piece, size))) return 10;
            if (llama_decode(ctx, llama_batch_get_one(&token, 1))) return 11;
        }
        llama_sampler_free(sampler);
        llama_memory_clear(llama_get_memory(ctx), true);
        if (!packet(nullptr, 0)) return 12;
    }
    return 0;
}

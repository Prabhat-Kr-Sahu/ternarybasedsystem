// E002, x86 AVX2. Inputs in [-40,40], weights in [-4,4], columns fixed at 4096.
#include <immintrin.h>
#include <cstdint>

static inline __m256i load32(const int8_t* p) {
    return _mm256_loadu_si256(reinterpret_cast<const __m256i*>(p));
}

static inline int sum8(__m256i x) {
    auto v = _mm_add_epi32(_mm256_castsi256_si128(x), _mm256_extracti128_si256(x, 1));
    v = _mm_hadd_epi32(v, v);
    return _mm_cvtsi128_si32(_mm_hadd_epi32(v, v));
}

// VPMADDUBSW adds adjacent products. The maximum absolute pair sum is
// 2*4*40 = 320, so the saturating instruction never clips in this test.
static inline __m256i pairs(__m256i magnitudes, __m256i signed_x) {
    return _mm256_maddubs_epi16(magnitudes, signed_x);
}

extern "C" __declspec(dllexport)
void matvec(int rows, const int8_t* w, const int8_t* low, const int8_t* x, int32_t* out) {
    for (int i = 0; i < rows; ++i) {
        auto a = _mm256_setzero_si256(), b = a;
        for (int k = 0; k < 4096; k += 32) {
            auto v = load32(x + k), u = load32(w + i * 4096 + k);
            auto signed_x = _mm256_sign_epi8(v, u);
            if (low) {
                // Trit signs select x, -x or 0. Widen and sum using unit coefficients.
                auto s = _mm256_sign_epi8(v, load32(low + i * 4096 + k));
                a = _mm256_add_epi16(a, pairs(_mm256_set1_epi8(1), signed_x));
                b = _mm256_add_epi16(b, pairs(_mm256_set1_epi8(1), s));
            } else {
                auto p = pairs(_mm256_abs_epi8(u), signed_x);
                a = _mm256_add_epi32(a, _mm256_madd_epi16(p, _mm256_set1_epi16(1)));
            }
        }
        // Separate planes accumulate at most 256*40 = 10240 per int16 lane.
        if (low) {
            auto ones = _mm256_set1_epi16(1);
            out[i] = 3 * sum8(_mm256_madd_epi16(a, ones)) + sum8(_mm256_madd_epi16(b, ones));
        } else {
            out[i] = sum8(a);
        }
    }
}

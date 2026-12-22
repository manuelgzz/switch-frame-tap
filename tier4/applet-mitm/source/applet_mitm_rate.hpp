// Network QP controller. No platform dependencies; host-testable.
#pragma once
#include <cstdint>

namespace sft::rate {
struct Controller {
    unsigned quiet = 0;
    unsigned busy_windows = 0;

    // Samples span 12 frames. React immediately to a nearly blocked sender,
    // wait for two moderately busy samples, and recover only after five clear
    // samples. The user-selected QP is the quality ceiling, not a target bitrate.
    unsigned Update(unsigned current, unsigned base, unsigned busy) {
        if (busy > 97) {
            quiet = busy_windows = 0;
            return current + 3 > 44 ? 44 : current + 3;
        }
        if (busy > 85) {
            quiet = 0;
            if (++busy_windows >= 2) {
                busy_windows = 0;
                return current < 44 ? current + 1 : 44;
            }
        } else {
            busy_windows = 0;
            if (busy < 55) {
                if (++quiet >= 5) {
                    quiet = 0;
                    return current > base ? current - 1 : base;
                }
            } else {
                quiet = 0;
            }
        }
        return current;
    }
};
}

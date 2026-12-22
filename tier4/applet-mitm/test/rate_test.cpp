#include "applet_mitm_rate.hpp"
#include <cassert>

int main() {
    sft::rate::Controller c;
    unsigned q = 24;
    q = c.Update(q, 24, 98); assert(q == 27);
    q = c.Update(q, 24, 90); assert(q == 27);
    q = c.Update(q, 24, 90); assert(q == 28);
    for (int i = 0; i < 4; ++i) { q = c.Update(q, 24, 20); assert(q == 28); }
    q = c.Update(q, 24, 65); // neutral interrupts recovery
    for (int i = 0; i < 4; ++i) { q = c.Update(q, 24, 20); assert(q == 28); }
    q = c.Update(q, 24, 20); assert(q == 27);
    for (int i = 0; i < 100; ++i) q = c.Update(q, 24, 10);
    assert(q == 24);
    for (int i = 0; i < 100; ++i) q = c.Update(q, 24, 100);
    assert(q == 44);
    sft::rate::Controller new_session;
    assert(new_session.Update(24, 24, 90) == 24);
}

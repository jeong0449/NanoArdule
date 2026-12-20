#ifndef ARDULE_COMPACT_H
#define ARDULE_COMPACT_H
#include <stdint.h>
#include <stddef.h>
#include <stdarg.h>
#include <string.h>

// A modulo-2^32 deadline is unambiguous when less than half a counter
// cycle ahead (or behind). Zero is a valid deadline after rollover.
static const uint32_t MAX_TIMER_WAIT = 0x7FFFFFFFUL;
static inline bool deadlineReached(uint32_t now, uint32_t deadline) {
  return (uint32_t)(now - deadline) <= MAX_TIMER_WAIT;
}

// Check before multiplying, including any already scheduled future lead
// (e.g. the MULTI start delay). Never wrap a long delta into an early note.
static inline bool advanceTickDeadline(uint32_t &deadline, uint32_t now,
                                       uint32_t ticks, uint32_t tickUs) {
  uint32_t limit = MAX_TIMER_WAIT;
  if (!deadlineReached(now, deadline)) {
    uint32_t lead = deadline - now;
    if (lead > limit) return false;
    limit -= lead;
  }
  if (!tickUs || (ticks && ticks > limit / tickUs)) return false;
  deadline += ticks * tickUs;
  return true;
}

// Exact floor(value * num / den) without 64-bit arithmetic.
// Report overflow beyond the deadline horizon rather than silently wrapping.
static inline bool scaleBpm32Checked(uint32_t value, uint16_t num, uint16_t den,
                                    uint32_t &result) {
  if (!den) return false;
  if (!num) { result = 0; return true; }
  uint32_t q = value / den;
  uint32_t r = ((value % den) * (uint32_t)num) / den;
  if (q > (MAX_TIMER_WAIT - r) / num) return false;
  result = q * num + r;
  return true;
}

// Existing bounded scaling policy for normal tempo/beat calculations.
static inline uint32_t scaleBpm32(uint32_t value, uint16_t num, uint16_t den) {
  if (!den) return value;
  uint32_t result;
  return scaleBpm32Checked(value, num, den, result) ? result : MAX_TIMER_WAIT;
}

// Only the formats used by the LCD and path builders: %s, %d, %u,
// minimum field width, left alignment, and zero padding. Bounded output.
static void arduleFormat(char *out, size_t size, const char *fmt, ...) {
  if (!size) return;
  char *p = out;
  char *end = out + size - 1;
  va_list ap;
  va_start(ap, fmt);
  while (*fmt && p < end) {
    if (*fmt != '%') { *p++ = *fmt++; continue; }
    ++fmt;
    bool left = (*fmt == '-'); if (left) ++fmt;
    bool zero = (*fmt == '0'); if (zero) ++fmt;
    uint8_t width = 0;
    while (*fmt >= '0' && *fmt <= '9') width = width * 10 + (*fmt++ - '0');
    char digits[7];
    const char *s;
    bool negative = false;
    char kind = *fmt;
    if (!kind) break;
    ++fmt;
    if (kind == 's') s = va_arg(ap, const char *);
    else if (kind == 'd' || kind == 'u') {
      uint16_t n;
      if (kind == 'd') {
        int16_t v = (int16_t)va_arg(ap, int);
        negative = v < 0;
        n = negative ? (uint16_t)(0u - (uint16_t)v) : (uint16_t)v;
      } else n = (uint16_t)va_arg(ap, unsigned int);
      char *d = digits + sizeof(digits) - 1;
      *d = 0;
      do { *--d = '0' + n % 10; n /= 10; } while (n);
      s = d;
    } else { *p++ = kind; continue; }
    size_t len = strlen(s) + negative;
    uint8_t pad = width > len ? width - len : 0;
    if (!left && !zero) while (pad && p < end) { *p++ = ' '; --pad; }
    if (negative && p < end) *p++ = '-';
    if (!left && zero) while (pad && p < end) { *p++ = '0'; --pad; }
    while (*s && p < end) *p++ = *s++;
    if (left) while (pad && p < end) { *p++ = ' '; --pad; }
  }
  *p = 0;
  va_end(ap);
}
#endif

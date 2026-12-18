selection only. codes archived december 17–18 2026 pt or unverified. no live stock check.

pad order is board-defined. treat LinkE 3V3 and 5V as outputs, never reference inputs. leave both disconnected. target self-powered; fixture senses target voltage at high impedance and disconnects debug drives when absent. verify probe revision, pin mapping and injection before use.

logic owns supervisor and pullup. blank USER.RST_MODE=11 leaves PC3 GPIO; require 00 readback, pulse verification and corrupt-image recovery over debug. PC16 unused; float PC10/11 aliases. no USB or serial loader credit with RGB loading PA2/3. keep independent interruption through programming, reset and watchdog failure.

reserve USART1 PB10/25 TX to A1 and PB11/26 RX from A2Y. peer supplies B only. TI specifies high impedance below 100 mV on either supply or disconnected. verify intermediate ramps, leakage, open contacts, baud margin and reset traffic before peer connection. reject stale frames; link loss cancels preheat, never unlocks. confirm simultaneous pin budget across lanes.

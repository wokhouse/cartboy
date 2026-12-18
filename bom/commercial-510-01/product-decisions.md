# product decisions · new architecture only

selection brief, not a change to the 1s bench hold or approval to build. prioritize a simple, compact implementation. keep the game processor off the standalone prototype. preserve independent physical shutdown; formal verification is optional.

| decision | direction |
|---|---|
| a · power | stepped screen control, presets fine if simpler. no required increment, unit, voltage range or topology. repeatable performance on the reference cartridge; no unverified voltage claims. |
| b · preheat | one fixed, deliberately requested, cancellable timed mode. no continuous manual firing. duration and power not selected. |
| c · compatibility | design against ILEVA FCC01 1 ml as representative of common 510 oil carts. no unusual-cartridge search or universal compatibility claim. |
| d · size | miniature game boy form and controls. single protected replaceable flat lithium pouch with keyed temperature lead; pick a family with several sizes. electrical requirements now; dimensions and capacity later. |
| e · cable | no heating, including preheat, with cable attached. |
| f · game absent | standalone auto-draw at an accepted setting if straightforward. no special fallback or extra controls. a lost connection or reboot must not clear a lock or initiate heating. |
| g · controls | on-screen settings and lock operated with game buttons. no dedicated vape controls in final product. temporary prototype button only. |
| h · authority | deliberate user settings, lock and preheat requests only; no autonomous game actions. vape controller validates commands, owns heating limits, reports state and can refuse. |
| i · benchmark | CCELL Palm Pro for user behavior, not a source of validated settings or proof of safety. |

## next component decision

Compare CH32X035G8R6 against CSU32M11-SOP16 with the same required functions. Check exact toolchain, programmer, pin and memory budget, required external components and JLC assembly. Treat USB-C charging separately from native USB data. Confirm puff switch assembly, cable detection, protected cell electrical envelope, fault interruption and output behavior before claiming a complete solution. Count all external support and interface parts. Do not select enclosure, display, game processor or final cell dimensions in this pass.

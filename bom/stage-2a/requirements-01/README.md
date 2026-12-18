# 2a | which protections follow from the user outcomes?

## what you chose

- One standalone validation board. No game MCU. Use the ILEVA FCC01 1 ml as the representative cartridge, not a claim of universal compatibility. (brief, [1]:3-9)
- Provide repeatable stepped settings and automatic draw. Allow one deliberate, fixed, timed preheat that you can cancel. No continuous manual firing. [1]:7-14
- No heating with a cable inserted, even a dead one. Preserve independent physical shutdown for draw and preheat. A reboot cannot start heating or clear a lock. (brief, [1]:3 [1]:11-12)
- Target commercial safety parity under foreseeable use and faults, not survival of arbitrary board fractures. Palm Pro is the behavior reference, not a safety certificate. (brief, [1]:15)

**Recommendation:** keep the protections in scope. Do not freeze the five implementations as user requirements. The evidence does not justify removing any protection. You do not need to choose a mechanism.

## what the project added

These are engineering judgments. The current architecture still governs until a separate review accepts equivalent protection. [matrix.csv](matrix.csv) gives each hazard, pass condition and evidence needed before a change.

1. **USB | require proof of an empty port, not a switch count.** Mechanical detection is the project baseline. A single welded contact can make an empty port and a dead plug look identical. Two switches can still share one mechanical blind spot. Keep the single-fault challenge and require measured travel through full withdrawal. [4]:12 [5]:48-59
2. **TEMP | keep all four areas in the thermal assessment.** A cool pouch cannot rule out a hot port, charger or output. Four sites do not imply four adequate sensors. Accept a shared observation only if it bounds each local extreme in time, including loss of contact. [4]:13 [5]:65-68
3. **LEVEL | separate wrong output from dangerous output.** A high setting can pass an absolute limit while violating a low request. Require actual agreement or refusal. Retain the independent level check unless a separate safety bound covers every wrong setting and preheat. A safe mismatch would still fail the performance requirement. [4]:11 [5]:78 [7]:3-7
4. **FAULT | retain the stop, not necessarily a particular memory device.** Normal completion requires release. An independent timeout locks. Severe faults remain blocked across power loss until local service returns the device to locked. This is project policy. A boot lock alone can admit an ordinary unlock despite hidden damage. [4]:9 [4]:21 [5]:80-82 [5]:103
5. **CHARGE | retain an independent way to stop cell current.** This is an explicit architecture requirement, not a user choice of two circuits. Test the claim at the battery terminals, not the heater switch. Each surviving stop must work when the other fails. A shared false temperature reading can defeat both. [4]:13 [5]:67-68 [5]:102

## what would count as a pass

This review proposes engineering criteria, not results or standard clauses. Consider each credible fault separately with a real stop demand. Include a stalled controller, a failed-on power path, a stuck request, reset and loss of sensing. Count one shared cause as one fault. A stop demand is not a second fault. Also require successful authorized operation so a permanently disabled board cannot pass. [4]:7-13 [4]:18 [5]:54-57

For both modes, require a physical cutoff outside the controller and converter. Include short circuits, excess current, timeout and loss of permission. A held request must not restart output. Preheat must end on cancellation, draw or loss of its request source. No extension, automatic repeat or direct transfer to draw. Require release and fresh authorization. [4]:8-9 [4]:13 [4]:21 [5]:103

Before a pass, establish limits for current, delivered energy, temperature, timing and measurement error for the actual load and pack. Include stored energy after cutoff. Demonstrate that the worst response stays inside each limit and precedes any retry. Missing bounds mean **open**, not safe. No advertised preset, example threshold or timer value qualifies a limit. [1]:7-8 [4]:11-19 [5]:65 [5]:103

## disconnected validation is not product qualification

- **Now:** desk review only. No cell, heater, powered tests or release. The matrix describes future evidence, not permission to run a test. [4]:17-19
- **Disconnected 2a:** retain onboard charging, logic supply, real puff input, regulated output, protection, recovery access and temporary controls. No fitted game interface or second logic board. A future isolated, current-limited fixture can observe dummy-load and emulated cell currents. It cannot substitute for onboard protection. An absent energy source limits what the test can prove. [5]:9-16 [5]:38 [4]:18
- **Eventual product:** qualify the finished pack, plug travel, enclosure temperatures, dry pressure path and actual FCC01 response. Recheck game controls, stale requests, loss of link and isolation. The game cannot command power or clear faults. A disconnected demonstration cannot establish these results. [1]:12-15 [4]:8-13 [4]:17-19

## how strong is the evidence?

- **User:** the current brief and decision record control. The older recommendation against preheat conflicts with the brief. It is not a standard clause. [1]:8 [2]:17
- **Standard:** the local review covers UL 8139 scope and public test topics. It does not establish applicable mandatory clauses, a legal obligation, certification or a required architecture. Electrical scope does not establish consumable or physiological safety. [2]:3-8
- **Vendor claim:** Palm Pro lists presets and preheat. Ziva Pro gives a release instruction. PCKT Two advertises pass-through. These descriptions cannot establish hidden protections or parity. [3]:3-5 [6]:5 [6]:11-16
- **Measured:** no qualifying 2a measurements in these sources. Health Canada reports charging incidents, not a root cause or failure rate. The cited thermography used modified cartridges. Neither establishes the required circuit. [2]:10-15 [4]:18-21
- **Engineering inference:** the fault challenges and acceptance criteria are recommendations. **Unknown:** an unverified mechanism, omitted manual detail or missing measurement provides no safety credit and no permission to delete protection.

## sources

`brief` means the current user request. `[n]:a-b` identifies local source n and inclusive physical lines, including the CSV header as line 1. The local reviews supply vendor and standard references. No external checks.

- [1] [product decisions](../../commercial-510-01/product-decisions.md)
- [2] [standards and incident review](../../commercial-510-01/standards/findings.md)
- [3] [commercial claims by model](../../commercial-510-01/parity/matrix.csv)
- [4] [architecture 02](../../architecture-02/README.md)
- [5] [standalone 2a assumptions](../simplification-02/README.md)
- [6] [commercial source keys and evidence limits](../../commercial-510-01/parity/findings.md)
- [7] [regulator screen](../screen-01/regulator/notes.md)

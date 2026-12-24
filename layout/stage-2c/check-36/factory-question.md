Subject: Standard SMT feasibility for five double-sided boards — C49230424, C160352 and narrow lands

Hello JLCPCB engineering,

Before we submit a design, could you check one library entry? Your page for C49230424, YTL YLLCGQ-01-2718-DA1, shows SMD-4P and Wave Soldering. Its four contacts are underneath, including a ground ring around an air port. We need the as-stocked part, not a custom or alternate sensor.

1. Can you check the stocked reel and drawing revision, including the FS01-2718-DA1 reference in the packing table? Which drawing controls pin 1 (TM): open or grounded? Which port receives negative pressure?
2. Can your Standard double-sided line use the verified surface-mount process and correct the classification before stencil generation? Can you place it on the last pass with a nozzle clear of the port? Please state reflow limits, pass count, cleaning restrictions and inspection method.
3. Can your standard process hold a 0.50 mm nonplated port, 1.07/1.45 mm copper ring and four paste sectors totaling 0.5271 mm²? What drill and paste registration tolerances, foil thickness and seal inspection apply? Please flag any unsupported dimensions instead of altering the hole or cuts.
4. Can that same process support 0.40 mm pitch, 0.20 mm individual lands, 0.11 mm routing, filled and capped 0.15 and 0.30 mm via drills? Can you solder four recessed USB shell stakes in plated slots without paste? What soldering, panel support and inspection steps apply?

5. Can you support 34.5 × 56.5 mm finished boards, red mask, white legend both sides and ENIG? There are 18 nominal bodies inside a 2.5 mm edge setback, including overhanging ports and switches. In particular, rear C160352 has 0.04 mm nominal body setback, 1.04 mm copper pad setback, and two separate mechanical tabs. Can rails, panel spacing and depanel tooling accommodate it, or what setback do you require? Please confirm the pickup offset, permitted pass count, tab solder volume, retention on the second pass and orientation before any change.
6. Can you review the small legend (0.80 mm nominal text and 0.15 mm minimum pen) without removing polarity or service cues? Please also confirm stack, plating, panel rails and inspection constraints. The two auxiliary sensor lands have no paste and are not placement sites. No battery, external probe or heater is to be fitted or powered.

This is a process inquiry only. Please do not start an order or substitute any parts.
gap 3 — hold. keep five board alarms separate. stock archived only; live assembly unknown. prefer TLV7012DDFR (archived 549) over the unsourced screen comparator; neither is qualified.

integral NTC → BQ25185DLHR pin 6 TS/MR, internal bias only, supplemental charge stop. example worst entry margins: cold −125.62 mV at 0 °C, hot −100.43 mV at 45 °C (findings.md:41–53). no passive series/shunt fix, dummy or discharge credit. verify open clamp, short/factory mode and recovery.

require separately retained pouch contact, not assumed present. second divider → pins 3/6; pin 1 HOT_OK drops on short, pin 7 COLD_OK on open. use intersection of finished-pack charge/discharge windows if viable. prove curve, offset, hysteresis, self-heating, lag, gradients and post-stop rise. plausible detachment or shared comparator failure can mask both flags; require independent fault detection.

CHG_OK requires valid pouch, port and charger windows plus TS validity → both gap 5 stops. DSG_OK requires valid pouch and port windows plus output clearance → draw and preheat stops. deny startup, rail loss, broken or false-healthy signals. gap 11 retains trips before retry; recovery alone never restarts. switching and final voting excluded. no release.

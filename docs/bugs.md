# Playtest reports

Agent playtest of the release candidate, 2026-12-26 (reports and shots in `work/playtest/p1..p3/`). Chapters 1-9 by
warping, plus a cold-boot start through the tutorial.

- [x] (fixed) My Profile, Combine field: "c" of "120 sec" cut by the box edge. Unit is now "s" (D16).
- [x] (fixed) sc_ev_190/200: "......What is?" answered "Isn't it amazing!?" badly; `'Fifth'` in single quotes; one
  awkward line (MessScenario 760, 763, 771).
- [x] (ruled: keep) Boss scan charts split long names inside the small circle ("Fuyuno- / ryu", "Daimyo- / abu"): the
  circle is 37 px, and the split is at a part of the name.
- [x] (ruled: the game's own) Warped `sc_ev_100`, `170`, `180` stop on a page; the Japanese ROM does the same (100 and
  170, 180 compared).

Human QA of v1.0, from 2026-12-27 (reports in `work/qa/human/`).

- [x] (fixed, confirmed by the user) 001 Name entry: typed letters drifted off their cells. The field is drawn full-width now
  (`0x0211C54E`); the stored name is still half-width.

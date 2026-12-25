# Phase 9 decisions

| ID | Decision | Instead of | Why |
|---|---|---|---|
| N1-1 | Firefox, WebKit and the WebKit phone run the journey, layout, navigation, squad and Endless specs; the full suite runs in Chromium desktop and the 360 px touch project | Every spec in five projects | CI time would roughly triple for little extra signal |
| N1-2 | Play (hub and Packs page) is one constant, `PLAY`, that resumes the stored Endless run or starts one at the remembered difficulty, Easy for a new player | A setup screen first | R910 |
| N1-3 | The component examples page is `/dev/components`, 404 in production builds | Storybook | No new dependency |

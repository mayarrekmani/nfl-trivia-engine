import type { Squad } from "./api";
import { APP_NAME } from "./brand";

/** The squad drawn in code: eight plain cards on a field-green board. No logos, photos or fonts beyond the system's. */
export function squadImage(squad: Squad): Promise<Blob | null> {
  const W = 1200, H = 675, cw = 270, ch = 230;
  const c = document.createElement("canvas");
  c.width = W; c.height = H;
  const g = c.getContext("2d");
  if (!g) return Promise.resolve(null);
  g.fillStyle = "#14532d"; g.fillRect(0, 0, W, H);
  g.fillStyle = "#fff"; g.font = "bold 40px sans-serif";
  g.fillText(`${APP_NAME}: my squad, ${squad.overall} overall`, 40, 62);
  squad.slots.forEach((s, i) => {
    const x = 40 + (i % 4) * (cw + 25), y = 110 + Math.floor(i / 4) * (ch + 30);
    g.fillStyle = "#f8fafc"; g.fillRect(x, y, cw, ch);
    g.fillStyle = "#0f172a"; g.font = "bold 22px sans-serif";
    g.fillText(s.slot.replace(/\d$/, ""), x + 14, y + 34);
    if (!s.card) { g.font = "20px sans-serif"; g.fillText("Empty", x + 14, y + 120); return; }
    g.font = "bold 72px sans-serif"; g.fillText(String(s.card.shown), x + 14, y + 112);
    g.font = "bold 24px sans-serif"; g.fillText(s.card.display_name.slice(0, 20), x + 14, y + 160, cw - 28);
    g.font = "18px sans-serif"; g.fillText(`${s.card.position}, ${s.card.rarity}, ${s.card.series}`, x + 14, y + 196, cw - 28);
  });
  g.fillStyle = "#d1fae5"; g.font = "16px sans-serif";
  g.fillText("A fan-made trivia game. Not affiliated with or endorsed by the NFL or any team.", 40, H - 24);
  return new Promise((done) => c.toBlob(done, "image/png"));
}

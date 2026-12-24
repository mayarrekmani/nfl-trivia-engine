import { ImageResponse } from "next/og";
import { loadShare } from "@/lib/share";
import { APP_NAME } from "@/lib/brand";

export const alt = `${APP_NAME} result`;
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default async function Image({ params }: { params: Promise<{ id: string }> }) {
  const s = await loadShare((await params).id);
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", background: "#0B1220", color: "#EEF2F7", borderTop: "24px solid #FFC21A" }}>
        <div style={{ display: "flex", fontSize: 56 }}>{APP_NAME}</div>
        <div style={{ display: "flex", fontSize: 240, color: "#FFC21A" }}>{s ? `${s.score}/${s.total}` : "?"}</div>
        <div style={{ display: "flex", fontSize: 48 }}>{s ? `${s.mode === "grid" ? "Daily Grid" : "Daily Challenge"}, ${s.day}` : "Unofficial fan project"}</div>
      </div>
    ),
    size,
  );
}

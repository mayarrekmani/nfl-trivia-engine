import { ImageResponse } from "next/og";
import { APP_NAME, TAGLINE } from "@/lib/brand";

export const alt = `${APP_NAME}: ${TAGLINE}`;
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

/** The link preview, drawn in code: the down marker, the name and field lines. No photo, no logo. */
export default function Preview() {
  return new ImageResponse(
    (
      <div style={{ width: "100%", height: "100%", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", background: "#0F1B2D", color: "#F7F8F4" }}>
        <svg width="190" height="190" viewBox="0 0 32 32" fill="#FFC21A">
          <path fillRule="evenodd" d="M5 1h22v22H5zM17.5 4 9 15.5V18h8.5v2.5H21V18h2.5v-3H21V4zM17.5 9.5V15h-4z" />
          <path d="M14.5 23h3v6h-3zM9 29h14v2.5H9z" />
        </svg>
        <div style={{ display: "flex", fontSize: 104, fontWeight: 700, marginTop: 24 }}>{APP_NAME}</div>
        <div style={{ display: "flex", fontSize: 44, marginTop: 8, color: "#FFC21A" }}>{TAGLINE}</div>
        <div style={{ display: "flex", gap: 78, marginTop: 44 }}>
          {Array.from({ length: 11 }, (_, i) => <div key={i} style={{ width: 6, height: 54, background: "#3E6B4F" }} />)}
        </div>
      </div>
    ),
    size,
  );
}

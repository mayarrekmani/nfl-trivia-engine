import Hub from "@/components/arcade/Hub";
import ModeList from "@/components/ModeList";

export default function Home() {
  return (
    <>
      <div className="stack" style={{ gap: 12 }}>
        <h1>NFL Trivia Engine</h1>
        <p>Trivia built from real nflverse data, from 1999 on. Pick a mode.</p>
      </div>
      <Hub />
      <ModeList />
    </>
  );
}

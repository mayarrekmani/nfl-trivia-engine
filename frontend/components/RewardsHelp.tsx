/** How a round is paid. The numbers are the server's rules (docs/game-design.md). */
export default function RewardsHelp() {
  return (
    <details className="help">
      <summary>How rewards work</summary>
      <ul className="small">
        <li>A right answer earns XP. Harder questions and a run of right answers pay more.</li>
        <li>XP earns coins. Every new level gives a gift, shown next to your level bar.</li>
        <li>Each mode has a daily XP limit. Past it you can keep playing, but that mode pays nothing until tomorrow.</li>
        <li>A wrong or passed round never takes anything away.</li>
        <li>Coins buy card packs, with the odds shown before you buy. Nothing costs real money.</li>
      </ul>
    </details>
  );
}

const RARITIES = ["Common", "Uncommon", "Rare", "Elite", "Iconic"];

/** Rarity the same way everywhere: pips and the name, so colour is never the only cue. */
export default function Rarity({ rarity }: { rarity: string }) {
  const pips = RARITIES.indexOf(rarity) + 1;
  return <span className={`rarity r-${rarity.toLowerCase()}`}><span aria-hidden="true">{"◆".repeat(pips)}{"◇".repeat(5 - pips)}</span> {rarity}</span>;
}

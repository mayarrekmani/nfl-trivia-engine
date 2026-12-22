// What a player reads when the API refuses something. The API's short developer strings never show.
const KNOWN: Record<string, string> = {
  no_valid_combination: "No challenge fits these settings. Choose an easier difficulty, widen the season range or include the postseason, then start again.",
  "not enough coins": "You do not have enough coins for that yet. Nothing was charged.",
  "not enough training points": "You need more training points for that upgrade.",
  "this pack has no cards yet": "This pack has no cards yet. Nothing was charged.",
  "you do not own that card": "You do not own that card.",
  "this card is at its top level": "This card is already at its top level.",
  "this card changed; reload and try again": "This card changed. Reload the page and try again.",
  "a card can fill only one slot": "A card can fill only one slot.",
  "that position cannot play in a squad": "That position cannot play in a squad.",
  "round already over": "That round is already over. Start the next one.",
  "round not finished": "Finish the round first.",
  "no more clues": "That was the last clue.",
  "no re-spins left": "You have no re-spins left.",
  "that slot is already filled": "That slot is already filled.",
  "finish today's puzzle first": "Finish today's puzzle first.",
  "there is nothing to import": "There is no saved progress to import.",
  "request refused": "That request was refused. Reload the page and try again.",
};

function byStatus(status: number): string {
  if (status === 404) return "That is no longer here. Reload the page and try again.";
  if (status === 409) return "Something changed while you were playing. Reload the page and try again.";
  if (status === 429) return "Too many tries. Wait a minute, then try again.";
  if (status >= 500) return "The game server had a problem. Try again in a moment.";
  return "That did not work. Check what you entered and try again.";
}

export function friendly(detail: string, status: number): string {
  if (KNOWN[detail]) return KNOWN[detail];
  const length = /(username|password): String should have at (least|most) (\d+)/.exec(detail);
  if (length) return `Your ${length[1]} needs at ${length[2]} ${length[3]} characters.`;
  if (/^(QB|WR[12]?|RB[12]?|TE|FLEX|DEF) takes /.test(detail)) return `${detail}.`;
  // the API's own sentences for players start with a capital and end with a stop
  return /^[A-Z][^_]*[.!?]$/.test(detail) ? detail : byStatus(status);
}


export const multiplier = { easy: 1, medium: 1.5, hard: 2, expert: 3, random: null } as const;
// switched-on modes are appended after the first three, so nothing on screen moves when they arrive
export const modes = [
  { href: "/who", mode: "player_identification", title: "Who's that player?", text: "Name the player from the headshot in three attempts." },
  { href: "/roulette", mode: "statistical_roulette", title: "Statistical Roulette", text: "Name players who cleared a statistical line for a team." },
  { href: "/detective", mode: "career_detective", title: "Career Detective", text: "Work out the player from clues. Fewer clues, more points.", feature: "detective" },
  { href: "/dreamteam", mode: "dream_team", title: "Dream Team", text: "Build the best lineup you can under one rule.", feature: "dreamteam" },
  { href: "/grid", mode: "grid", title: "Grid", text: "Fill nine squares with players who meet both the row and the column.", feature: "grid" },
  { href: "/endless", mode: "endless", title: "Endless", text: "Practice: three lives and a mix of every question.", feature: "endless" },
  { href: "/connections", mode: "connections", title: "Connections", text: "Four players share one thing. Find it.", feature: "connections" },
  { href: "/daily", mode: "daily", title: "Daily Challenge", text: "The Ultimate Run and a grid, the same for everyone, once a day.", feature: "daily" },
] as const;

export const modeNames: Record<string, string> = {
  player_identification: "Who's That Player", statistical_roulette: "Statistical Roulette", random_generator: "NFL Roulette (retired)",
  grid: "Grid", career_detective: "Career Detective", dream_team: "Dream Team", endless: "Endless", connections: "Connections",
  milestone: "Milestones", daily: "Daily Challenge",
};

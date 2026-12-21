
export const multiplier = { easy: 1, medium: 1.5, hard: 2, expert: 3, random: null } as const;
// switched-on modes are appended after the first three, so nothing on screen moves when they arrive
export const modes = [
  { href: "/who", mode: "player_identification", title: "Who's that player?", text: "Name the player from the headshot in three attempts." },
  { href: "/roulette", mode: "statistical_roulette", title: "Statistical Roulette", text: "Name players who cleared a statistical line for a team." },
  { href: "/wheels", mode: "random_generator", title: "NFL Roulette", text: "Spin six wheels and answer the challenge they build." },
  { href: "/detective", mode: "career_detective", title: "Career Detective", text: "Work out the player from clues. Fewer clues, more points.", feature: "detective" },
  { href: "/dreamteam", mode: "dream_team", title: "Dream Team", text: "Build the best lineup you can under one rule.", feature: "dreamteam" },
  { href: "/grid", mode: "grid", title: "Grid", text: "Fill nine squares with players who meet both the row and the column.", feature: "grid" },
  { href: "/endless", mode: "endless", title: "Endless", text: "Three lives and a mix of every question. How far can you get?", feature: "endless" },
  { href: "/connections", mode: "connections", title: "Connections", text: "Four players share one thing. Find it.", feature: "connections" },
  { href: "/milestones", mode: "milestone", title: "Milestones", text: "Name a player who reached the mark in a single season.", feature: "challenges2" },
  { href: "/daily", mode: "daily", title: "Daily Challenge", text: "Three rounds and a grid, the same for everyone, once a day.", feature: "daily" },
] as const;

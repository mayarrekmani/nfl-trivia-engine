const paths = {
  check: "M5 12.5l4.5 4.5L19 7",
  sound: "M4 9h4l5-4v14l-5-4H4zM17 9a4 4 0 010 6M19.5 6.5a8 8 0 010 11",
  mute: "M4 9h4l5-4v14l-5-4H4zM17 9l5 6M22 9l-5 6",
  x: "M6 6l12 12M18 6L6 18",
  clock: "M12 7v5l3 2M12 3a9 9 0 100 18 9 9 0 000-18z",
  flame: "M12 3c1 4 5 6 5 11a5 5 0 01-10 0c0-2 1-3 2-4 0 2 1 3 2 3 0-4-1-6 1-10z",
  unlock: "M7 11V8a5 5 0 019.5-1.5M5 11h14v9H5z",
  lock: "M7 11V8a5 5 0 0110 0v3M5 11h14v9H5z",
  reroll: "M20 11a8 8 0 00-14-4L4 9M4 4v5h5M4 13a8 8 0 0014 4l2-2M20 20v-5h-5",
  user: "M12 12a4 4 0 100-8 4 4 0 000 8zM4 21c0-4 3.5-6 8-6s8 2 8 6",
  chevron: "M6 9l6 6 6-6",
  sun: "M12 8a4 4 0 100 8 4 4 0 000-8zM12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.5L19 5",
  moon: "M20 14.5A8 8 0 019.5 4 8 8 0 1020 14.5z",
  warning: "M12 4l10 17H2zM12 10v5M12 18v.5",
  spinner: "M12 3a9 9 0 019 9",
  menu: "M4 7h16M4 12h16M4 17h16",
} as const;
export type IconName = keyof typeof paths;

/** Inline SVG icon on a 24px grid. Decorative unless `label` is given. */
export default function Icon({ name, label, className = "" }: { name: IconName; label?: string; className?: string }) {
  return (
    <svg className={`icon ${name === "spinner" ? "spin " : ""}${className}`} viewBox="0 0 24 24" role={label ? "img" : undefined} aria-label={label} aria-hidden={label ? undefined : true}>
      <path d={paths[name]} />
    </svg>
  );
}

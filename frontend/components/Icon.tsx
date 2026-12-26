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
  star: "M12 3l2.8 5.7 6.2.9-4.500 4.4 1.1 6.200-5.600-2.900-5.600 2.9 1.100-6.200L3 9.600l6.200-.9z",
  search: "M10.500 4a6.500 6.500 0 100 13 6.500 6.500 0 000-13zM15.500 15.500L21 21",
  grid: "M4 4h16v16H4zM4 9.300h16M4 14.700h16M9.300 4v16M14.700 4v16",
  link: "M10 14a4 4 0 005.700 0l3-3a4 4 0 00-5.700-5.700l-1 1M14 10a4 4 0 00-5.700 0l-3 3A4 4 0 0011 18.700l1-1",
  flag: "M6 21V4M6 4h12l-3 4 3 4H6",
  pack: "M6 3h12l-1 2 1 2v12l-1 2H7l-1-2V7l1-2zM6 7h12M9 12h6",
  coin: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 8v8M9.5 10h4M9.5 14h4",
  book: "M12 6c-2-2-5-2-8-1v13c3-1 6-1 8 1 2-2 5-2 8-1V5c-3-1-6-1-8 1zM12 6v13",
  trophy: "M8 4h8v6a4 4 0 01-8 0zM8 6H4c0 3 2 5 4 5M16 6h4c0 3-2 5-4 5M12 14v4M8 21h8M9 18h6",
  calendar: "M4 6h16v14H4zM4 10h16M8 3v4M16 3v4",
  swords: "M4 4l11 11M4 4v3l11 11M20 4L9 15M20 4v3L9 18M13 17l3 3M11 17l-3 3",
  external: "M14 4h6v6M20 4l-9 9M18 14v5H5V6h5",
  podium: "M9 20V8h6v12M3 20v-7h6M15 11h6v9M2 20h20",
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

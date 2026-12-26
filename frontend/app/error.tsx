"use client";
import ButtonLink from "@/components/ButtonLink";

export default function Broken({ reset }: { error: Error; reset: () => void }) {
  return (
    <>
      <h1>Flag on the play</h1>
      <p role="alert">Something went wrong on this screen. Your progress is saved on the server.</p>
      <p className="row"><button type="button" className="btn" onClick={reset}>Try again</button><ButtonLink href="/">Back to the hub</ButtonLink></p>
    </>
  );
}

import type { Metadata } from "next";
import ButtonLink from "@/components/ButtonLink";
import { APP_NAME } from "@/lib/brand";

export const metadata: Metadata = { title: `Privacy · ${APP_NAME}` };

export default function Privacy() {
  return (
    <>
      <h1>Privacy</h1>
      <div className="card">
        <p>{APP_NAME} is a personal, fan-made project. It is free, shows no ads and sells nothing.</p>
        <h2>What is stored</h2>
        <ul>
          <li>No email address is ever asked for or stored.</li>
          <li>Without an account: your scores, cards and coins, linked to a random id your browser makes.</li>
          <li>With an account: also your username, which others see on leaderboards, and your password as a one-way hash.</li>
          <li>A sign-in cookie, kept for up to 30 days, and a few settings in your browser.</li>
          <li>Daily totals such as rounds played, with nothing that identifies a person. No tracking or analytics service is used.</li>
        </ul>
        <h2>Who else sees your address</h2>
        <p>The companies that host the website and the server keep their own technical logs. Player headshots load from the NFL&apos;s image host.</p>
        <h2>Deleting</h2>
        <p><b>Delete account</b> on the Account page removes your account and its data. Play without an account cannot be matched to you afterwards, so clearing this site&apos;s data in your browser is how you leave it.</p>
        <div><ButtonLink href="/account">Go to Account</ButtonLink></div>
      </div>
    </>
  );
}

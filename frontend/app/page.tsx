import Hub from "@/components/arcade/Hub";
import HomeMenu from "@/components/HomeMenu";
import HowToButton from "@/components/HowToButton";
import Wordmark from "@/components/Wordmark";
import { TAGLINE } from "@/lib/brand";

export default function Home() {
  return (
    <>
      <div className="home-hero">
        <h1><Wordmark size={72} /></h1>
        <p>{TAGLINE}</p>
        <HowToButton />
      </div>
      <Hub><HomeMenu /></Hub>
    </>
  );
}

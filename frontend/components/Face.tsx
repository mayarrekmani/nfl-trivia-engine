import Photo from "./Photo";

/** A player's picture in a circle; a drawn silhouette when there is none or the link is dead. */
export default function Face({ url, alt = "" }: { url?: string | null; alt?: string }) {
  // shown at about 130px at most, so half the card-sized picture is plenty
  return <Photo className="face" url={url?.replace("/f_auto,q_auto,w_480/", "/f_auto,q_auto,w_240/")} alt={alt} loading="lazy" fallback={
    <svg className="face" viewBox="0 0 40 40" role={alt ? "img" : undefined} aria-label={alt || undefined} aria-hidden={alt ? undefined : true}>
      <circle cx="20" cy="15" r="8" /><path d="M5 40c0-10 7-15 15-15s15 5 15 15z" />
    </svg>
  } />;
}

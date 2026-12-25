import Link from "next/link";

export default function NotFound() {
  return (
    <>
      <h1>Out of bounds</h1>
      <p>There is no page at this address.</p>
      <p><Link href="/" className="btn">Back to the hub</Link></p>
    </>
  );
}

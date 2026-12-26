import ButtonLink from "@/components/ButtonLink";

export default function NotFound() {
  return (
    <>
      <h1>Out of bounds</h1>
      <p>There is no page at this address.</p>
      <p><ButtonLink variant="primary" href="/">Back to the hub</ButtonLink></p>
    </>
  );
}

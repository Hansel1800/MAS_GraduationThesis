export async function sendUserMessage( agent: string, message: string) {
  const res = await fetch("/api/chat", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ agent, message }),
  });
  if (!res.ok) throw new Error("API error");
  return res.json();
}
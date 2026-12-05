/** Demo / trial sessions can browse the panel but must not launch scans. */
export const isReadOnlyUser = (user) => {
  const key = String(user?.premium_key || "").toLowerCase();
  return key === "demo" || key === "trial";
};

export const isDemoUser = (user) =>
  String(user?.premium_key || "").toLowerCase() === "demo";

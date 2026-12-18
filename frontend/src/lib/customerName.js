export function extractFirstName(customerName) {
  if (typeof customerName !== "string") return null;
  const normalizedName = customerName.trim().replace(/\s+/g, " ");
  return normalizedName ? normalizedName.split(" ")[0] : null;
}

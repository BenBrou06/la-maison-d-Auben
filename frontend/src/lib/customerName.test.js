import { extractFirstName } from "./customerName";

describe("extractFirstName", () => {
  test.each([
    ["Benjamin Brou", "Benjamin"],
    ["Jean-Pierre Martin", "Jean-Pierre"],
    ["  Benjamin   Brou  ", "Benjamin"],
    [null, null],
    ["", null],
    ["   ", null],
  ])("extracts a usable first name from %p", (customerName, expected) => {
    expect(extractFirstName(customerName)).toBe(expected);
  });
});

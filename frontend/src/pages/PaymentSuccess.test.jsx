import React, { act } from "react";
import { createRoot } from "react-dom/client";
import { MemoryRouter } from "react-router-dom";
import { getOrderBySession, getPaymentStatus } from "@/lib/api";
import PaymentSuccess from "./PaymentSuccess";

global.IS_REACT_ACT_ENVIRONMENT = true;

jest.mock("@/lib/api", () => ({
  API: "",
  getOrderBySession: jest.fn(),
  getPaymentStatus: jest.fn(),
}));

describe("PaymentSuccess", () => {
  let container;
  let root;

  beforeEach(() => {
    container = document.createElement("div");
    document.body.appendChild(container);
    root = createRoot(container);
  });

  afterEach(() => {
    act(() => root.unmount());
    container.remove();
    jest.clearAllMocks();
  });

  async function renderSuccessPage() {
    await act(async () => {
      root.render(
        <MemoryRouter initialEntries={["/paiement/succes?session_id=cs_test_example"]}>
          <PaymentSuccess />
        </MemoryRouter>,
      );
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }

  test("shows the personalized message after Stripe confirms payment", async () => {
    getPaymentStatus.mockResolvedValue({ payment_status: "paid" });
    getOrderBySession.mockResolvedValue({
      customer_name: "Jean-Pierre Martin",
      product_name: "Produit",
      amount: 5.99,
      currency: "eur",
      download_token: "token",
    });

    await renderSuccessPage();

    expect(container.textContent).toContain("Merci Jean-Pierre pour ton achat ! 🌿");
  });

  test("keeps the generic message when a paid legacy order has no customer name", async () => {
    getPaymentStatus.mockResolvedValue({ payment_status: "paid" });
    getOrderBySession.mockResolvedValue({
      product_name: "Produit",
      amount: 5.99,
      currency: "eur",
      download_token: "token",
    });

    await renderSuccessPage();

    expect(container.textContent).toContain("Merci pour votre achat 🌿");
  });

  test("does not show a success message before payment is confirmed", async () => {
    getPaymentStatus.mockResolvedValue({ payment_status: "pending" });

    await renderSuccessPage();

    expect(container.textContent).not.toContain("Merci");
    expect(getOrderBySession).not.toHaveBeenCalled();
  });
});

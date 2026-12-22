import {
  completeProductViewTransitionCommit,
  createProductViewTransitionCommit,
} from "./productViewTransition";

describe("product view transition commit", () => {
  afterEach(() => {
    jest.useRealTimers();
  });

  test("resolves only when the matching product route commits", async () => {
    const commit = createProductViewTransitionCommit("demo-produit", "detail");
    let resolved = false;
    commit.promise.then(() => {
      resolved = true;
    });

    completeProductViewTransitionCommit("autre-produit", "detail");
    await Promise.resolve();
    expect(resolved).toBe(false);

    completeProductViewTransitionCommit("demo-produit", "detail");
    await expect(commit.promise).resolves.toBeUndefined();
  });

  test("releases an older pending transition when a new one starts", async () => {
    const first = createProductViewTransitionCommit("premier", "detail");
    const second = createProductViewTransitionCommit("second", "detail");

    await expect(first.promise).resolves.toBeUndefined();
    completeProductViewTransitionCommit("premier", "detail");
    let secondResolved = false;
    second.promise.then(() => {
      secondResolved = true;
    });
    await Promise.resolve();
    expect(secondResolved).toBe(false);

    completeProductViewTransitionCommit("second", "detail");
    await expect(second.promise).resolves.toBeUndefined();
  });

  test("releases a transition if its route never commits", async () => {
    jest.useFakeTimers();
    const commit = createProductViewTransitionCommit("demo-produit", "detail");

    jest.advanceTimersByTime(500);

    await expect(commit.promise).resolves.toBeUndefined();
  });
});

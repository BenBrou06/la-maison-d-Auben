const VIEW_TRANSITION_COMMIT_TIMEOUT_MS = 500;

let pendingCommit = null;

export const createProductViewTransitionCommit = (slug, destination) => {
  pendingCommit?.resolve();

  let resolvePromise;
  const promise = new Promise((resolve) => {
    resolvePromise = resolve;
  });
  const commit = {
    slug,
    destination,
    promise,
    timeoutId: null,
    resolve: null,
  };

  commit.resolve = () => {
    if (pendingCommit === commit) {
      clearTimeout(commit.timeoutId);
      pendingCommit = null;
    }
    resolvePromise();
  };
  commit.timeoutId = setTimeout(commit.resolve, VIEW_TRANSITION_COMMIT_TIMEOUT_MS);
  pendingCommit = commit;

  return commit;
};

export const completeProductViewTransitionCommit = (slug, destination) => {
  if (pendingCommit?.slug === slug && pendingCommit.destination === destination) {
    pendingCommit.resolve();
  }
};

export const navigateWithProductViewTransition = ({
  navigate,
  to,
  state,
  slug,
  destination,
}) => {
  const commit = createProductViewTransitionCommit(slug, destination);
  let navigationStarted = false;

  try {
    const transition = document.startViewTransition(() => {
      navigationStarted = true;
      navigate(to, { state });
      return commit.promise;
    });

    if (transition.ready) {
      transition.ready.catch((error) => {
        if (process.env.NODE_ENV !== "production") {
          console.warn("[view-transition] Native transition skipped; navigation continued.", error);
        }
      });
    }
    transition.finished?.then(commit.resolve, commit.resolve);
  } catch (error) {
    commit.resolve();
    if (navigationStarted) throw error;
    navigate(to, { state });
  }
};

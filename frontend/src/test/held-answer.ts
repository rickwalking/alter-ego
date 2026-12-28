/** An answer that comes once the test lets it. */
export function held(answer: () => Response): {
  handler: () => Promise<Response>;
  release: () => void;
} {
  let release = (): void => undefined;
  const waits = new Promise<void>((done) => {
    release = done;
  });
  return {
    handler: async () => {
      await waits;
      return answer();
    },
    release: () => release(),
  };
}

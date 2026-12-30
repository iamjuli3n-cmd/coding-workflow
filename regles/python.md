# Professional Python basics

- **One function, one job**, with a name that says what it returns. Split when a part makes sense on its own, not just to make it shorter.
- **Reuse before you write.** Look in the project for a function that already does the work. Each rule lives in one place only.
- **Fix the cause, not the symptom.** If a shared function is wrong, fix it, not each of its callers.
- **Stay in scope.** Add no option, layer or parameter that the ticket does not ask for.
- **Pick the right structure.** `dict` or `set` to look things up, `deque` to remove from the front. No nested loop over the same data when grouping or sorting is enough.
- **Reject invalid data at the entry point**, with the error the ticket specifies. Catch only the exceptions you know how to handle.
- **Do not modify the arguments you receive.** For data with a fixed shape, prefer a `dataclass(frozen=True)` to a dictionary.
- **Comment the why** when the code does not show it. Never describe what the line does.
- **Test the edges**: empty, zero, first and last value, just before and just after a threshold.

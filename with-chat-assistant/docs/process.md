How we work on with-chat-assistant/.

One issue per session. Status lives only in GitHub issues; do not tick checkboxes in the plan.

1. Read the issue and the plan task it links to, including Global Constraints and Review Focus in the plan. If the issue and the plan disagree, stop and ask.
2. Check that the issues it depends on are closed.
3. Write failing tests, then the code. Stay within the issue; propose anything extra as a new issue.
4. Run the whole test suite.
5. Add a JOURNAL.md entry, in the format given at its top.
6. Show the user the result and wait for approval before committing.
7. Commit with "Closes #N" in the message body and push.

Changes to the plan or the spec follow steps 5 to 7, without "Closes #N" when there is no issue. An entry is needed only when something was decided or corrected; typo fixes do not get one.

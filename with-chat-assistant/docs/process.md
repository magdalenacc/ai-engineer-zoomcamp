How we work on with-chat-assistant/.

One issue per session. Status lives only in GitHub issues; do not tick checkboxes in the plan.

1. If the issue has no acceptance criteria, groom it first, following with-chat-assistant/docs/team/product-manager.md. Implement it in a separate session.
2. Read the issue and the plan task it links to, including Global Constraints and Review Focus in the plan. The issue decides behaviour, the plan decides technique. If that does not settle a conflict, stop and ask.
3. Check that the issues it depends on are closed.
4. Write failing tests, then the code. Stay within the issue; propose anything extra as a new issue.
5. Run the whole test suite. Check the result against every acceptance criterion.
6. Add a JOURNAL.md entry, in the format given at its top.
7. Show the user the result and wait for approval before committing.
8. Commit with "Closes #N" in the message body and push.

Changes to the plan or the spec follow steps 6 to 8, without "Closes #N" when there is no issue. An entry is needed only when something was decided or corrected; typo fixes do not get one.

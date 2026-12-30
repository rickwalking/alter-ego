Feature: The owner invites companies and sets their limits (AE-0803)

  Scenario: The owner sees every company
    Given a company that worked today and somebody who was invited
    When the owner opens the companies
    Then each one shows what it used of its limits, and the invitation its last day

  Scenario: Nobody was invited yet
    When the owner opens the companies
    Then the page says how to begin

  Scenario: The owner changes the limits of a company
    When the owner changes a number, removes a limit and saves
    Then exactly these limits are sent, and the page says that they were saved

  Scenario: The limits of all together
    When the owner opens the limits of all together
    Then there are no people, no autopilot and no pause

  Scenario: The owner pauses a company
    When the owner confirms the pause
    Then only the pause changes, and the studio can be opened again

  Scenario: The owner invites somebody
    When the owner writes a name and an email
    Then the link is shown once, with the address the person opens

  Scenario: An invitation that is not possible
    When the email already signs in to the site
    Then the page says so and keeps what was written

  Scenario: Another link or no invitation
    Given somebody who did not come in yet
    When the owner asks for another link or cancels the invitation
    Then the new link is shown, or the invitation is taken back after a question

  Scenario: An invited person sets their studio up
    Given a link that works
    When the person answers the questions and creates a password
    Then the studio is set up, they are signed in and see where carousels are made

  Scenario: A short password
    When the person creates a password that is too short
    Then nothing is sent, and the page says how long it has to be

  Scenario: A link that does not work
    When somebody opens a link that expired, was used or has no code
    Then the page says to ask for another one

  Scenario: The person changes their studio later
    When they change an answer and save
    Then the answers are sent, and the page says when they count

  Scenario: The people of a paused company
    When the studio answers that the company is paused
    Then they read that it is paused

  Scenario: The menu of a studio made here
    When its people open the menu
    Then "Your studio" is there, and it is not in the other studios

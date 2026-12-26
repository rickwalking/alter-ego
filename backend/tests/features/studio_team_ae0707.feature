Feature: Name the team behind each step

  Scenario: A studio that changed nothing has the default team
    Given a company that never changed its team
    When its user opens the team
    Then the six roles are listed with their default names

  Scenario: A company added later has the same team
    Given a made-up company with no settings of its own
    When its user opens the team and renames the writer
    Then the default names are listed first and the new name after

  Scenario: A renamed agent stays inside its company
    Given two companies
    When a user of one renames the writer
    Then only that company sees the new name

  Scenario: How an agent works reaches its step
    Given the writer was told to use short sentences
    When a new carousel is written
    Then the writing prompt carries that text and the other steps do not

  Scenario: No instructions leave the prompts as they are
    Given nobody told the team how to work
    When a carousel is made
    Then every prompt equals the one before this change

  Scenario: Too long a text is refused
    Given a text above the limit
    When it is saved
    Then it is refused and the earlier text stays

  Scenario: A text cannot pass for the rules
    Given a text that closes its own tag and gives orders
    When it reaches a prompt
    Then it stays between its tags and before every rule of the step

  Scenario: The autopilot takes a name only
    Given the autopilot of a studio
    When someone renames it and tells it how to work
    Then the text is refused and the name alone is kept

  Scenario: Going back to the default
    Given a renamed writer
    When the default name and no text are saved
    Then the studio has no change stored for the writer

  Scenario: Nobody signed in
    Given a visitor who is not signed in
    When they open the team or rename the writer
    Then it is refused

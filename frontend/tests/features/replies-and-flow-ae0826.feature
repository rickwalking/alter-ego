Feature: Requests and approvals in the slides step
  As a person who finishes a carousel
  I want the page to go on with me
  So that I do not search for what changed or what comes next

  Scenario: Both languages change together
    Given a suggestion of the writer with words for both languages
    When the person uses it
    Then both texts change as one step to undo

  Scenario: One language stays as it is
    Given a suggestion for one language only
    When it is shown
    Then it says that the other language stays as it is

  Scenario: The other text changed meanwhile
    Given a suggestion for both languages
    When the text in the other language is changed before it is used
    Then the suggestion is dropped and the page says why

  Scenario: Slides that were named and stayed
    Given an answer of the writer about a request
    When two named slides did not change
    Then the answer names them

  Scenario: Other texts while the pictures are ready
    Given a carousel whose pictures are ready
    When the person asks for a change below the editor
    Then the request goes to the texts

  Scenario: Who changes the layout
    Given a carousel at its slides
    When the person looks below the editor
    Then the page says that the designer does not change the layout
    And it says where the person can

  Scenario: The next slide after an approval
    Given slides that wait for their approval
    When the person approves one
    Then the next slide without an approval is shown
    And the button to approve has the focus

  Scenario: An approval that is refused
    Given a slide that a check holds
    When the person approves it
    Then the page stays on that slide

  Scenario: New texts show by themselves
    Given the editor open on the slides
    When a change asked for below the editor is done
    Then the slides show the new texts without a reload

  Scenario: The designs on a phone
    Given the form for a new carousel on a phone
    When the designs are listed
    Then each design has its name and a small preview
    And the chosen one shows its description and a large preview
    And every design can be chosen by keyboard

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

  Scenario: Asking about a text of an approved slide
    Given an approved slide
    When the person opens one of its texts
    Then the page says that the slide has to be reopened before asking
    And it offers to reopen it
    And once it is open the person can ask for a change

  Scenario: Asking about a text of a finished carousel
    Given a finished carousel
    When the person opens a text
    Then they can ask for a change at once

  Scenario: The slide was approved by someone else meanwhile
    Given a slide that is open on the page
    When a request about it is refused because it is approved
    Then the page says that it is approved and has to be reopened

  Scenario: New texts leave the person where they were
    Given the editor open on another slide than the first
    When new texts arrive
    Then the same slide is shown in the same language

  Scenario: The slide the person had open is gone
    Given the editor open on the last slide
    When the new texts have no such slide
    Then the first slide is shown

  Scenario: A slide that does not exist
    Given a request that names a slide the carousel does not have
    When the answer is shown
    Then it says that there is no such slide

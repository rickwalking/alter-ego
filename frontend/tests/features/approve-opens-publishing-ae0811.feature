Feature: An approval leads to the publish buttons
  As a person who approves a carousel
  I want to land on the buttons that publish or schedule it
  So that I do not have to look for them

  Scenario: The approval is being worked on
    Given a carousel at the final review
    When the person approves it and the server accepts
    Then the reviewer's column is in view and has the focus
    And it says who works on the carousel

  Scenario: The publish buttons come by themselves
    Given an approval that is being worked on
    When the carousel is approved
    Then the publishing part is in view and has the focus
    And "Publicar agora" and "Agendar" are there

  Scenario: The files are still being made
    Given an approval whose files are not there yet
    When the carousel is approved
    Then the page says that the files are being made
    And the publishing part is in view once they are there

  Scenario: The approval fails
    When the server refuses the approval
    Then the review stays open with the error in view

  Scenario: The person went on to something else
    Given an approval that is being worked on
    When the person chooses another slide
    And the carousel is approved
    Then the focus stays on that slide

  Scenario: The person opened another tab
    Given an approval that is being worked on
    When the person opens another tab and the carousel is approved
    And the person comes back
    Then nothing is scrolled or focused

  Scenario: An approved carousel is opened
    When a person opens a carousel that is already approved
    Then nothing is scrolled or focused

  Scenario: Approving publishes nothing
    When the person approves the carousel
    Then nothing is sent to a publish or schedule address

  Scenario: An older answer does not undo the approval
    Given a state that was asked for before the approval
    When it answers after the approval was accepted
    Then the carousel is still being worked on

  Scenario: An approval the page did not expect is read again
    Given a page that believes that the carousel waits for a decision
    When the live events say that it is approved
    Then the state is read again before it is shown

Feature: The editor says at once what cannot change
  As a person who opens a published carousel
  I want to know before I edit that its texts stay
  So that I do no work that is refused at the end

  Scenario: A published carousel is opened
    Given a published carousel whose texts cannot change
    When its slides are opened in the editor
    Then the page says so before anything is edited

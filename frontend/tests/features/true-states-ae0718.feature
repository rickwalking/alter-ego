Feature: The pages say how a carousel really is
  As a person who works on a carousel
  I want to read what is happening and what can change
  So that I neither wait for nothing nor do work that is refused at the end

  Scenario: A published carousel is opened
    Given a published carousel whose texts cannot change
    When its slides are opened in the editor
    Then the page says so before anything is edited

  Scenario: A carousel that waits in line makes nothing yet
    Given a carousel whose next step waits for another one
    When its page is open
    Then no pictures are said to be made

  Scenario: A step without pictures to make shows no count of them
    Given a carousel whose slides need no generated pictures
    When its images step runs
    Then the page does not say that 0 pictures are being made

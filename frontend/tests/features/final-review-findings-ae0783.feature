Feature: The reviewer says what is wrong with the finished carousel
  At the final review the agent names the faults it found, each with the way to its
  slide. It says that there is nothing to look at only when every check ran and found
  nothing.

  Background:
    Given a carousel that waits for the approval at the final review

  Scenario: The faults are named with the way to their slide
    Given the review found an empty picture on slide 2 and a cut point on slide 3
    Then the side column lists both, each with the button of its slide
    And the button of slide 3 shows slide 3 large

  Scenario: The same fault on several slides is one line
    Given the pictures of slides 1, 2 and 3 are empty and the text of slide 2 is cut
    Then the reviewer counts two points
    And the empty pictures are one line with a link to each of the three slides

  Scenario: A missing text is told in plain words
    Given slide 2 has no main text in English
    Then the side column says "Falta o texto principal em inglês"

  Scenario: A fault two checks found is listed once
    Given the stored report and the review name the same text of slide 2
    Then the side column lists it once

  Scenario: Nothing was found and every check ran
    Given the review has no points and every check ran
    Then the reviewer says that there is nothing to look at

  Scenario: A check could not run
    Given the review has no points and could not check the pictures
    Then the reviewer does not say that there is nothing to look at
    And the side column says that the pictures could not be checked
    And the person can ask to check again

  Scenario: Points and a check that could not run
    Given the review found a point on slide 2 and could not check the sources
    Then the side column shows the point and that the sources could not be checked

  Scenario: The review did not come with the state
    Given the state of the carousel has no review
    Then the reviewer says that the carousel is being checked
    And the page asks for the state once more

  Scenario: The review does not come at all
    Given the state of the carousel has no review after it was asked again
    Then the reviewer says that the carousel could not be checked
    And the person can ask to check again

  Scenario: Points of an earlier step without the review
    Given the stored report has a point and the review does not come
    Then the side column shows the point and that the carousel could not be checked

  Scenario: A step is running
    Given a revision is being made
    Then the reviewer says that the check comes when the step is done

  Scenario: Every fault is told in Portuguese and in English
    Then each fault and each check has a text in both languages

Feature: The research facts reach every checker whole
  As the person who signs a carousel
  I want whoever checks the texts to read everything the research found
  So that a true deadline is not taken out because its law was cut off

  Scenario: A law at the end of long facts is read
    Given facts longer than what a person may type, with a deadline at their end
    When the research is settled, the fresh texts are checked or a person asks for a change
    Then the deadline is in what the model reads
    And the model is not told that something is missing

  Scenario: A wrong deadline is read next to the right one
    Given a text with a wrong deadline and long facts with the right one at their end
    When the fresh texts are checked
    Then the model reads both
    And its correction replaces the wrong deadline

  Scenario: A source reaches the plan whole
    Given a source longer than what a person may type
    When it is summed up, planned from or the plan is changed
    Then its last sentence is in what the model reads

  Scenario: Facts beyond their own limit are not cut in silence
    Given facts longer than the limit of facts
    When a checker reads them
    Then the cut is logged with both lengths
    And the model is told that it reads a part, and what it may not conclude from that

  Scenario: A source beyond the limit says that it goes on
    Given one source longer than the limit of facts
    When it is summed up, planned from or the plan is changed
    Then its text ends with a note that the end is missing

  Scenario: Nobody writes that a source does not say something
    Given the research is settled or the fresh texts are checked
    When the model is asked
    Then it is told never to write that a source does not say something

  Scenario: A web page that is cut is logged
    Given a web page longer than the limit of one page
    When it is read
    Then its beginning is kept as before and the cut is logged

  Scenario: What a person types keeps its limit
    Given a wish longer than what a person may type
    When the fresh texts are changed on request
    Then the wish is cut at the same length as before

  Scenario: Facts are cleaned like everything else
    Given facts with a phrase that tries to give the model orders
    When a checker reads them
    Then the phrase is gone and the facts are still marked as data

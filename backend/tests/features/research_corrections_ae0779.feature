Feature: What the research settled holds for every text

  Scenario: A false claim in the topic is told and corrected
    Given a topic that says something false
    When the first research is done
    Then the researcher names the claim and what the texts will say
    And the correction is kept with the carousel

  Scenario: A topic without a false claim starts as before
    Given a topic with nothing to correct
    When the first research is done
    Then nothing is said and nothing is kept

  Scenario: A correction of a person is kept
    Given a person who writes a correction and asks for no new source
    When the researcher answers
    Then the correction is kept with the earlier ones and the sources stay as they were

  Scenario: Every writer gets the corrections
    Given a carousel with a correction
    When the outline and the slides are written
    Then the correction comes first in what the writers are told
    And the check of the texts and a later wish read it as a fact

  Scenario: The researcher says what is missing
    Given a person who asked for two things
    When only one of them is in the research
    Then the answer says that a part was done, and which part is missing

  Scenario: Without the last reading the round goes on
    Given a last reading of the research that fails
    Then the round ends as it did without it

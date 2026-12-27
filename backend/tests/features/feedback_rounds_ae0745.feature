Feature: Feedback on the research and on the slide plan is read, done and answered
  As a person reviewing a carousel
  I want what I write to change exactly what I mean
  So that I never fix the same thing twice or lose what was already good

  Scenario: Only the asked slide of the plan changes
    Given a slide plan waiting for its review
    When a person asks to correct slide 2
    Then slide 2 is corrected
    And every other slide is exactly as it was
    And the planner says what changed

  Scenario: A slide the person wants left alone stays
    Given a person writes "não mexa nos slides 3 e 4"
    When the planner answers with changes on slide 3 too
    Then slide 3 is exactly as it was

  Scenario: Leaving the rest alone limits the round to the named slides
    Given a person names slide 2 and asks to leave the rest
    When the planner answers with changes on other slides too
    Then only slide 2 changes

  Scenario: Wishes of earlier rounds stay in force
    Given a person already asked for a change of the plan
    When they ask for another one
    Then the planner reads the new wish and the earlier one

  Scenario: A wish the planner cannot meet is answered
    Given the number of slides is fixed
    When a person asks for only 5 slides
    Then the plan stays as it was
    And the planner says why

  Scenario: A changed rule needs a source that holds it
    Given a contract that cites its sources
    When a changed slide names a source nobody gave
    Then the planner is asked to correct its answer

  Scenario: A new opening asked for replaces the picked one
    Given the person picked an opening for slide 1
    When they ask for another title on slide 1
    Then the new title stays and the pick is forgotten

  Scenario: Turning a plan down without a word plans a new one
    Given a slide plan waiting for its review
    When it is refused without feedback
    Then a new plan is made

  Scenario: A plan that lost slides is planned again
    Given a plan with fewer slides than its contract
    When a revision is asked for
    Then a new plan is made

  Scenario: Web pages about something else never reach the research
    Given a search that finds another case of the same company
    When the researcher reads what it found
    Then those pages are left out
    And the researcher searches again in its own words

  Scenario: Nothing about the topic is said out loud
    Given no source is about the topic
    When the research ends
    Then the person is told
    And the autopilot stops and waits for them

  Scenario: Research goes on when the researcher cannot judge
    Given the model that judges the sources fails
    When a carousel starts
    Then the pages stay as the search gave them

  Scenario: What a person wrote is not sent to the search engine
    Given a person writes what the research misses
    When the research runs again
    Then the web is asked the researcher's own questions
    And only the new pages are read

  Scenario: Feedback that does not say what is missing gets a question back
    Given a person writes "não gostei"
    When the research runs again
    Then nothing is searched
    And the researcher asks what is missing

  Scenario: Sources a person does not want are taken out
    Given a person writes that the sources are about something else
    When the research runs again
    Then those sources and their summaries are gone
    And they do not come back with a later search

  Scenario: A source is taken out with a click
    Given a research review with two sources
    When a person takes out the first one
    Then the other source and its summary stay
    And no model is asked and no round is counted

  Scenario: The studio's own sources always stay
    Given a company whose studio brings its own sources
    When a person takes out all sources
    Then the studio's sources stay

  Scenario: The same sources are told in another way
    Given a person asks for the dates first
    When the research runs again
    Then every source is summed up again the way they asked

  Scenario: Sources can only be taken out while the research is reviewed
    Given a carousel past its research
    When a person takes out a source
    Then it is refused

Feature: Beta rehearsal of the insurance deployment

  Scenario: The template draws its own pictures
    Given a carousel of the insurance profile
    When the editor reads its workflow state
    Then the state says that no image will be generated

  Scenario: The slides take generated images
    Given a carousel of the personal profile
    When the editor reads its workflow state
    Then the state says that images are generated, as before

  Scenario: A number keeps its hyphenated word
    Given an English slide title with "30-day" near the end of a line
    When the slide is drawn
    Then "30-day" is never split between two lines

  Scenario: A slide without a text
    Given a slide whose points say everything and whose text is blank
    When the draft goes through the author's voice
    Then the text stays blank and no model is asked

  Scenario: The company's voice changes the wording only
    Given a slide of the insurance profile
    When it is rewritten in the company's voice
    Then the guide asks for the same facts and adds no advice of its own

  Scenario: The reviewer reads the whole slide against its source
    Given a deck that must cite its sources
    When the quality reviewer scores it
    Then it reads titles and points too, and has longer than a deck without sources

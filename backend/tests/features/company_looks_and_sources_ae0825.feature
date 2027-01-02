Feature: How a company's slides look and name their sources (AE-0825)
  A company chose two colours and is promised that every fact shows where it is from.
  Its slides keep both promises, in both languages. A carousel that exists already, and
  the personal studio, stay exactly as they are.

  Scenario: The wall of numbers draws the accent as it is
    Given a company set up through an invitation, with a mango, a light teal or a yellow accent
    When its wall of numbers is drawn
    Then the loud colour is exactly the chosen one
    And every text on it and beside it can be read

  Scenario: The film shows the accent
    Given a company set up through an invitation
    When its film is drawn
    Then the cover without a photo, the title card and the last slide stand on the chosen accent
    And the holes of the film and the strip with the source are in it
    And every text can be read, whatever the two colours are

  Scenario: An almost white accent stays apart from the soft colour
    Given a company whose accent is almost white
    Then the other shapes of its wall of numbers are darker than the accent

  Scenario: A carousel that exists already keeps its look
    Given a company's carousel made before the designs changed
    Then it is drawn with the colours it was made with
    And its labels are drawn as they were

  Scenario: A new carousel of a company gets the new look
    Given a company with its own colours
    When a carousel is made
    Then its stored profile names the edition of the designs
    And the profile of the personal studio is stored without one

  Scenario: A news carousel names its sources
    Given a company whose profile wants a source for each claim
    When a news carousel is planned from two sources
    Then the planner gets both under their ids and is asked for the source of each fact
    And a plan whose news slide names none is refused and asked for again
    And the source is on the drawn slide

  Scenario: News without a source to name is still planned
    Given the same company and a news carousel without any source
    Then it is planned without asking for one

  Scenario: News of the personal studio is planned as before
    Given a news carousel of the personal studio
    Then the planner is not asked for sources

  Scenario: The cover leaves the source to the slide with the fact
    Given a plan whose cover names a source that another slide names too
    Then the cover names none and the other slide keeps it
    And a source that only the cover names stays there

  Scenario: An English date is one day for every reader
    Given Portuguese slides that give the day 11/12/2025
    When the English ones write it as 11/12/2025 or as 12/11/2025
    Then both say December 11, 2025

  Scenario: A date nothing explains stays as it is
    Given an English date that could be two days and that no Portuguese text gives
    Then it is not changed

  Scenario: A repaired English text has the same dates
    Given an English text that is written again by a repair
    Then its dates are written like those of the other slides

  Scenario: No empty label on a company's own design
    Given a folder with a text for one of its two labels
    Then only the label with a text is drawn

  Scenario: "To" is said once
    Given a last slide whose label begins with the word "para"
    Then the printed word "para" is not over it
    And it is over a label that names somebody without that word

  Scenario: An added text that leaves the slide is reported
    Given a text a person added to a company's slide
    When it is moved over the side of the slide
    Then the check says that it leaves the slide

  Scenario: An added text that cannot be seen is reported
    Given a text a person added in the colour of the ground behind it
    Then the check says that it cannot be read

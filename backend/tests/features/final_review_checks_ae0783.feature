Feature: The reviewer looks at the finished carousel
  The final review used to repeat what the content step had stored, so it could say
  that nothing was wrong while pictures, texts, sources or the last slide were. Now the
  carousel itself is checked when it waits for the approval, and a check that cannot
  run is named.

  Background:
    Given a finished carousel that waits for a person at the final review

  Scenario: A carousel without faults has no points
    Given every slide has its texts in both languages and its picture
    Then the review has no points
    And every check ran

  Scenario: A slide without a picture is named
    Given the picture of slide 3 does not exist
    Then the review names slide 3 as one without a picture

  Scenario: A picture that is one plain colour is named
    Given the picture of slide 4 is a single colour
    Then the review names slide 4 as one with an empty picture

  Scenario: A slide that hides its picture is not missing one
    Given slide 3 has a colour behind its text and no picture
    Then the review does not name slide 3

  Scenario: An English title in the Portuguese texts is named
    Given the Portuguese title of slide 3 is "Impressing less could strengthen the relationship"
    Then the review names the Portuguese title of slide 3 as being in the wrong language

  Scenario: An English part inside a Portuguese text is named
    Given the Portuguese text of slide 3 has "in retrospect" in the middle
    Then the review names the Portuguese text of slide 3 as mixing languages

  Scenario Outline: A right text is not taken for the other language
    Given a text "<text>" in "<language>"
    Then its language is right

    Examples:
      | text                                        | language |
      | The Verge testa Gemini no Brasil            | pt       |
      | O framework de deploy da equipe             | pt       |
      | Ela disse "this is the way" e saiu          | pt       |
      | Lessons from a team in São Paulo            | en       |

  Scenario: A text that only one language has is named
    Given slide 3 has a text in Portuguese and none in English
    And slide 4 has a text in English and none in Portuguese
    Then the review names the missing English text of slide 3
    And the review names the missing Portuguese text of slide 4

  Scenario: A carousel in Portuguese only is not asked for English
    Given no slide has English texts
    Then the review has no point about English

  Scenario: A text that stops halfway is named on any slide
    Given the text of slide 1 ends in "o que a…"
    And a point of slide 2 is "O local do sinistro não deve ser"
    Then the review names the text of slide 1 and the point of slide 2 as cut

  Scenario: More points than the slide shows are named
    Given slide 2 has more points than its layout draws
    Then the review names slide 2 as not showing all of its points

  Scenario: Sources without an address are named
    Given a source of the research has a name and no address
    Then the review has one point about the sources

  Scenario: Sources that can be looked up are not named
    Given every source has an address or comes from the studio itself
    Then the review has no point about the sources

  Scenario: Another person on the last slide is named
    Given the texts speak as a persona who is not the person on the last slide
    Then the review names the last slide

  Scenario: The person on the last slide is the persona
    Given the name of the persona contains the name on the last slide
    Then the review does not name the last slide

  Scenario: A persona that signs its own carousel is not another person
    Given the carousel is signed by the persona of its texts
    When that persona is described with other words, or is gone
    Then the review does not name the last slide
    And it does not say that the last slide was not checked

  Scenario: A check that cannot run is named
    Given the folder with the pictures cannot be found
    Then the review says that the pictures were not checked
    And the other checks still ran

  Scenario: A carousel without slides was not reviewed
    Given the workflow has no slides
    Then the review says that the texts and the pictures were not checked

  Scenario: The persona of the texts is gone
    Given the persona the texts were written with does not exist any more
    Then the review says that the last slide was not checked

  Scenario: A company's carousel without scores
    Given a company's carousel with a rubric and no scores
    Then the review says that the scores were not checked

  Scenario: The page gets the review with the state of the carousel
    When the page asks for the state of the carousel
    Then the answer has the points and the checks that could not run

  Scenario: No review before the final step
    Given the carousel waits at another step
    When the page asks for the state of the carousel
    Then the answer has no review

Feature: A wish about the written texts changes only what it is about
  As a person reviewing the texts of a carousel
  I want what I ask for to change one text and nothing else
  So that I never lose a sentence I was happy with

  Scenario: Only the asked text changes
    Given seven written slides
    When a person asks for a new closing question on slide 7
    Then the text of slide 7 changes in both languages
    And every other text is exactly as it was
    And no slide is drafted again
    And the writer says what changed

  Scenario: Another slide than the named one stays
    Given a person asks for a change on slide 2
    When the writer answers with a change on slide 3 too
    Then slide 3 is exactly as it was

  Scenario: A slide the person wants left alone stays
    Given a person writes "não mexa no slide 3"
    When the writer answers with a change on slide 3
    Then slide 3 is exactly as it was

  Scenario: A wish the writer cannot meet is answered
    Given a person asks for something the author never told
    When the writer refuses it
    Then no text changes
    And the writer says why

  Scenario: A question back changes nothing
    Given a wish that names no text
    When the writer asks what is meant
    Then no text changes
    And the person sees the question

  Scenario: A part that was not done is told
    Given a wish with two parts
    When the writer does one and refuses the other
    Then the answer says that a part was done

  Scenario: All texts are written again only when asked for
    Given seven written slides
    When a person wants all texts written again
    Then the slides are drafted again
    And no answer of an earlier round is left

  Scenario: One language alone is asked about once
    Given an answer that changes a text in Portuguese only
    When the person did not speak of one language
    Then the writer is asked for the other language
    And a second answer in one language is taken as it is

  Scenario: The writer is told what it may not make up
    Given what the author told of themselves and what the research found
    When a person asks for a change
    Then the writer sees both, the limits of each text and the earlier wishes

  Scenario: Changes made by hand are taken along
    Given a person changed a title in the slide editor and did not apply it
    When they ask for a change to the texts
    Then the round starts from the title they wrote

  Scenario: Fixes sent with the request are used as sent
    Given a request that already carries edited slides
    When it is a wish about the texts
    Then the saved draft is not read

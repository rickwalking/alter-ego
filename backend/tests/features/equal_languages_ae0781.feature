Feature: The Portuguese and the English of a carousel say the same
  A text missing in one language, or only copied, reached the owner without a word.

  Scenario: A slide body without its English text holds the slide
    Given a slide with three complete points and a body only in Portuguese
    When the slides are checked
    Then the English body is named as missing and holds the slide

  Scenario: A Portuguese text that only the English has is named too
    Given a slide whose body is only in English
    When the slides are checked
    Then the Portuguese body is named and the English text is quoted

  Scenario: A point title copied from Portuguese holds the slide
    Given a point whose English title is the Portuguese one
    When the slides are checked
    Then the title is named as not translated and holds the slide

  Scenario: A name is the same in both languages
    Given a point titled "Claude Code" in both languages
    When the slides are checked
    Then nothing is named

  Scenario: Texts that give other figures are pointed out
    Given a Portuguese body with 40% and an English body with 60%
    When the slides are checked
    Then the figures of both are named without holding the slide

  Scenario: A figure written in words is the same figure
    Given "3 passos" in Portuguese and "three steps" in English
    When the two texts are compared
    Then they say the same

  Scenario: A figure written with its scale is the same figure
    Given a Portuguese text with "8 mil" and an English text with "8,000"
    When the two are compared
    Then they say the same
    And "80,000" in the English text would be pointed out

  Scenario: A Portuguese title written in English holds the slide
    Given a Portuguese title "I mistook a polished presentation for trust"
    When the slides are checked
    Then the Portuguese title is named as in the wrong language
    And the repair asks for it in Portuguese

  Scenario: An English title written in Portuguese holds the slide
    Given an English title "Quando eu parei de agradar"
    When the slides are checked
    Then the English title is named as in the wrong language
    And the repair asks for it in English

  Scenario: The same English sentence in both languages is wrong in Portuguese
    Given one English sentence as the title of both languages
    When the slides are checked
    Then only the Portuguese title is named

  Scenario: Names and terms both languages use are allowed
    Given titles such as "Human in the loop", "Machine learning" and "The New York Times"
    When their language is read
    Then none of them is called the wrong language

  Scenario: A missing text is written once
    Given a slide with a body only in Portuguese
    When the texts are repaired
    Then the English body is asked for and written
    And nothing holds the slide

  Scenario: A text that differs is asked for once
    Given an English body with another figure
    When the repair answers the same text again
    Then the text was asked for once
    And the difference is still named

  Scenario: Slides outside a revision are not compared
    Given a revision of another slide
    When the texts are repaired
    Then the differing text is not asked for

  Scenario: A repair that would hold a good slide is dropped
    Given slides that nothing holds and an English body with another figure
    When the model answers with a text that is too long
    Then the slides are as they were

  Scenario: A field is shortened in one language before the other
    Given a Portuguese and an English body over their limit
    When only one answer comes back
    Then the shorter text is kept

  Scenario: A carousel only in Portuguese needs no English
    Given a carousel only in Portuguese
    When the editor checks a slide without English texts
    Then no missing translation is named

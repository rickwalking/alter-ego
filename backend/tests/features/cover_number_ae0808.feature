Feature: The number on the cover is the number the carousel shows

  A cover says "6 ajustes" or "5 erros". The carousel shows its items in one list of at
  most four, or one on each slide. The writer joins facts to fit, so the number is
  settled when the slides are written.

  Scenario: The items are one list
    Given a cover that says "6 ajustes" and a list slide right after it with four of them
    When the slides are written
    Then the cover says "4 ajustes" before anything is translated
    And the last slide that repeats "6 ajustes" says "4 ajustes" too

  Scenario: The items are one on each slide
    Given a cover that says "Seis erros" and five slides after it, with a short list at the end
    When the slides are written
    Then the cover says "Cinco erros"

  Scenario: The carousel delivers the number
    Given a cover whose number is the size of a list, or not more than the slides that may each show one
    When the slides are written and checked
    Then nothing changes and nothing is named

  Scenario: The slides number their items
    Given a cover that says "5 erros" and titles that say "primeiro erro" to "quinto erro"
    When the slides are written and checked
    Then nothing changes and nothing is named

  Scenario: A number that is no promise of items stays
    Given a cover or a last slide with a price, a year, a percentage, a deadline, a share such as "1 em cada 3", or a number tied to a name
    When the slides are written and checked
    Then the number is as written

  Scenario: A quoted fact stays
    Given a cover with a number that the slides report as a fact
    When the slides are written and checked
    Then the number is as written

  Scenario: The sentence names the items itself
    Given a last slide that says "Confira estes quatro pontos: leite, forno, forma e tempo"
    When the slides are written and checked
    Then the number is as written

  Scenario: Named in both languages
    Given finished texts whose cover says six over a list of four, in Portuguese and in English
    When the slides are checked
    Then a warning names the cover in each language with the true number
    And the slide is not held

  Scenario: The repair settles both languages
    Given finished texts whose cover says six over a list of four
    When the slides are repaired
    Then both covers say four, without a call to the writer

  Scenario: One language says it another way
    Given an English cover whose number stands in the middle of the sentence
    When the Portuguese number is corrected
    Then the English one is corrected too

  Scenario: A list without its points is waited for
    Given a cover that says "4 ajustes" and a list slide whose points are not written yet
    When the slides are written
    Then the number is as written

  Scenario: One slide alone is not judged
    Given only some slides of a carousel
    When they are repaired
    Then no number on them changes

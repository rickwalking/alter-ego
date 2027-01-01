Feature: The echo design

  A design of pure lettering. One hill line runs through all slides, a word of the slide
  echoes along it, and narrow letters stand on it. The scenarios for every design family
  hold for it too: slide_design_families_ae0792 and company_slide_designs_ae0805.

  Scenario: One line runs through the whole carousel
    Given a carousel of five to ten slides
    Then the line leaves a slide where, and as steeply as, it enters the next one

  Scenario: The word that echoes
    Given a slide whose title has a word that the slide says again
    Then that whole word echoes, as the title writes it
    And a word in bold comes before one that is only said more often

  Scenario: Nothing echoes that would say something else alone
    Given a title that denies, warns or names somebody
    Or a word that says nothing alone, names a loss or a death, or is said again only in a denial
    Then no word echoes and the slide is drawn without an echo

  Scenario: The statement in narrow letters
    Given a text with a short phrase in bold
    Then that phrase stands on the line

  Scenario: Accents have room of their own
    Given narrow letters with accents or tails, as in PRÊMIO, ÓRGÃOS and AÇÃO
    Then no accent reaches the text above it, over a title of one line or of two
    And no tail reaches the accents or the text below it

  Scenario: No statement that is only half of the truth
    Given a bold phrase with a denial, a condition, a question, a number or half a word
    Then it does not stand on the line

  Scenario: A rule that is over is struck out
    Given a text that says that one named rule was repealed
    Then the rule is written on the slide and struck out

  Scenario: What is still in force is never struck out
    Given a text where the end of a rule is denied, planned, partial or asked about
    Or a text that only names a rule
    Then nothing is struck out

  Scenario: Somebody else's words stand between quotation marks
    Given a slide with the words of somebody else
    Then they are drawn between the curly marks that Portuguese and English use
    And marks that are already around them are not doubled

  Scenario: Portuguese and English do not mix
    Given the Portuguese word "no" in a title
    Then it denies nothing, while the English one does

  Scenario: The same carousel is always drawn the same
    When a carousel is drawn twice
    Then both drawings are the same

  Scenario: Drawn letters stay on the slide and off the texts
    Given short and longest texts, in both languages, with and without pictures
    Then every drawn letter lies inside its slide and over no text

  Scenario: No picture is generated for a design of pure lettering
    Given a carousel with this design
    Then no slide asks for a generated picture, in the personal studio and for a company
    And a photo that a person chose in the editor is still shown

  Scenario: The colours a company gave
    Given a company made in the studio whose main and accent colour can be read together
    Then both are used exactly as they are

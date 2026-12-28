Feature: A person's own text passes the voice check

  The automatic fix can leave a slide under the voice minimum and stop the whole
  carousel. A person who rewrites the slide answers for its words. The claim, wording
  and format rules hold as before.

  Scenario: The rewritten text is sent with the approval
    Given a company's carousel with one slide under the voice minimum
    When a person rewrites that slide and approves
    Then the approval is accepted
    And the slide is marked as written by a person

  Scenario: The rewritten text is saved before the approval
    Given a company's carousel with one slide under the voice minimum
    When a person saves a new text and the judge scores it low again
    Then the approval is accepted

  Scenario: The new text breaks a claim or wording rule
    Given a company's carousel with one slide under the voice minimum
    When a person rewrites that slide with a forbidden phrase and approves
    Then the approval is refused

  Scenario: Another slide was not rewritten
    Given a company's carousel with two slides under the voice minimum
    When a person rewrites one of them and approves
    Then the approval is refused for the voice score

  Scenario: Only the English of a text with parentheses changed
    Given a slide the model wrote with parentheses, under the voice minimum
    When a person changes only its English text and the parentheses are stripped
    Then the voice check holds the slide

  Scenario: Only the bold or the spacing changed
    Given a company's carousel with one slide under the voice minimum
    When a person changes no word of its Portuguese text
    Then the voice check holds the slide

  Scenario: The models write over a person's text
    Given a slide with a person's text
    When the text changes without a person
    Then the voice check holds the slide by its score

  Scenario: A repair changes no word of a person's text
    Given a slide with a person's text
    When a repair changes a dash or a capital
    Then the voice check still lets the slide by

  Scenario: The judge gives no score for a person's text
    Given a slide with a person's text and no answer from the judge
    When the slide still has the person's words
    Then it keeps the mark, and loses it with other words

  Scenario: The fix button corrects the English of a person's text
    Given a slide with a person's text, a low score and a banned phrase in English
    When the fix button is pressed
    Then the English is corrected
    And the person's Portuguese text stays and still passes

  Scenario: The fix scores higher and breaks as many rules
    Given a slide with a person's text that breaks a rule
    When a rewrite of its Portuguese scores higher and breaks as many rules
    Then the person's text stays

  Scenario: The fix leaves a person's text alone
    Given a slide with a person's text and a low score
    When the automatic fix looks for slides to rewrite
    Then it does not pick that slide for its voice

  Scenario: The system sends an edit
    Given a company's carousel with one slide under the voice minimum
    When the edit comes from the autopilot
    Then the voice check holds the slide

  Scenario: The owner rewrites a slide of a personal carousel
    Given a personal carousel with one slide under the voice minimum
    When the owner rewrites that slide and approves
    Then the approval is accepted
    And a slide the owner did not rewrite still needs its score

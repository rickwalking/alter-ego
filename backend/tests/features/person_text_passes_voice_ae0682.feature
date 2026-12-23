Feature: A person's own text passes the voice check of a company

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

  Scenario: Only the bold or the spacing changed
    Given a company's carousel with one slide under the voice minimum
    When a person changes no word of its Portuguese text
    Then the voice check holds the slide

  Scenario: The models write over a person's text
    Given a slide with a person's text
    When the text changes without a person
    Then the voice check holds the slide by its score

  Scenario: The fix leaves a person's text alone
    Given a slide with a person's text and a low score
    When the automatic fix looks for slides to rewrite
    Then it does not pick that slide for its voice

  Scenario: The system sends an edit
    Given a company's carousel with one slide under the voice minimum
    When the edit comes from the autopilot
    Then the voice check holds the slide

  Scenario: A personal carousel is approved as before
    Given a personal carousel with one slide under the voice minimum
    When the owner rewrites that slide and approves
    Then the approval is refused for the voice score

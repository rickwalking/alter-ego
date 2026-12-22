Feature: Slop gate
  As the owner of a business profile
  I want known generic patterns found by rules, not by taste
  So that a deck that looks machine-made never passes as approved

  Scenario: Gradient button
    Given a slide with a gradient-filled button
    When the slop gate runs
    Then the deck is blocked with the gradient rule and the slide number

  Scenario: Every visual rule fires
    Given the reference deck with one seeded visual pattern
    When the slides are exported
    Then the export stops with that rule's code and how to fix it

  Scenario: Sector cliché
    Given a heading that says "Proteja quem você ama"
    When the slop gate runs
    Then the deck is blocked and the phrase is quoted

  Scenario: Every copy rule fires
    Given a slide with one seeded generic phrase or heading
    When the slop gate runs
    Then the finding names the slide, the language, the field and a fix

  Scenario: Ordinary wording is left alone
    Given a plain sentence that only resembles a generic one
    When the slop gate runs
    Then nothing is reported

  Scenario: The reference deck has no slop
    Given the approved reference deck
    When the copy and the slides are checked
    Then no rule fires

  Scenario: A generic phrase is rewritten
    Given a deck whose only problem is a generic phrase
    When the content phase ends
    Then the field is rewritten by the repair loop and the deck can be approved

  Scenario: The translation follows a rewritten phrase
    Given a generic phrase that was rewritten in Portuguese
    When the repair loop continues
    Then the English field is translated again, or both languages go back and stay blocked

  Scenario: A heading without a word of the subject
    Given a heading that shares no word with the topic, the sources or the opening
    When the slop gate runs
    Then the heading is reported as a warning and does not stop the approval

  Scenario: A revision is told what is generic
    Given a deck blocked only by a generic phrase
    When the owner asks for a revision
    Then the drafting model gets the phrase and its slide

  Scenario: Repairs run out
    Given a model that keeps writing the generic phrase
    When the repair loop reaches its limit
    Then the deck stops at review as blocked and cannot be approved

  Scenario: A refused label is dropped
    Given an outline with a generic phrase as a handwritten label
    When the outline is stored
    Then the slide keeps its object and loses the label

  Scenario: The slop gate without claim rules
    Given a profile with the slop gate and no compliance rules
    When its deck is checked
    Then only the slop rules are applied

  Scenario: The personal profile is exempt
    Given a pedro deck in Neon Shell
    When its gates run
    Then the slop gate is not evaluated

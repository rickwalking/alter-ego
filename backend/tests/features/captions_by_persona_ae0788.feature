Feature: The texts of a persona speak of its own subject

  The personal prompts say that the author builds with AI. That is true of the owner of
  the studio only.

  Scenario: A persona's caption takes its subject from the carousel
    Given a carousel about cakes signed by a baker, in any of the three modes
    When its caption is asked for
    Then the request names the topic and the audience
    And it does not say that the author builds with AI, nor gives hashtags about AI

  Scenario: No text of a persona is asked for as a developer's
    Given a persona that is not the studio's own
    When its outline, opening lines, slides and caption are asked for
    Then none of the requests names a developer, software building or AI as the author's trade

  Scenario: The owner's texts are asked for as before
    Given a carousel of the studio's own persona, or one without a persona
    Then every request is the one it was before

  Scenario: A company keeps its own prompts
    Given a carousel of a company signed by one of its personas
    Then every request comes from the prompts of that company

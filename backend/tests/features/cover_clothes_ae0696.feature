@AE-0696 @backend @carousel
Feature: Covers keep to the author's usual kinds of clothes (AE-0696)
  The clothes of a written scene are everyday ones: shirt, t-shirt, polo shirt,
  knit sweater, hoodie or sweatshirt, overshirt, coat, raincoat or a jacket that is
  not black. The prompts ask for these and the server checks the answer.

  Scenario: The prompts name the kinds of clothes
    When the prompt of a scene or of "Mais ideias" is rendered
    Then it lists the usual kinds and the kinds that are not allowed
    And the other rules of the previous version stay

  Scenario: A scene with other clothes gives way to the next idea
    Given the first idea's clothes are outside the usual kinds
    And the second idea's clothes are a shirt
    When the scene is chosen
    Then the second idea is used

  Scenario: The brief is checked too
    Given an idea whose clothes field is a shirt and whose brief adds a skirt
    When the scene is chosen
    Then the idea is refused

  Scenario: Clothes that name no usual garment are refused
    Given an idea whose clothes field names only a fabric or an unknown garment
    When the scene is chosen
    Then the idea is refused

  Scenario: A black jacket is refused
    Given an idea with a black jacket
    When the scene is chosen
    Then the idea is refused

  Scenario: Words that only look like a garment are accepted
    Given a brief that says "vestido com uma camisa", "dressed" or "saia da tela"
    When the brief is checked
    Then it is accepted

  Scenario: No idea has usual clothes
    Given every idea of both answers has clothes outside the usual kinds
    When an automatic cover starts
    Then the cover is generated from the title with the previous instruction
    And no refused scene is stored or sent

  Scenario: "Mais ideias" drops other clothes
    Given one of the ideas has clothes outside the usual kinds
    When the ideas are read
    Then the other ideas are offered without it

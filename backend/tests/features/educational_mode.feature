Feature: Educational carousels
  A carousel can explain a rule without news and without a personal thesis.
  Every slide that states a rule names the source it comes from.

  Scenario: Explain a rule
    Given a sourced topic about life insurance beneficiaries
    When an educational outline is generated
    Then its roles follow the contract, with an overview and no news
    And every rule slide keeps its citation

  Scenario: Seven or eight slides
    Given the educational contract
    When it is sized to seven or eight slides
    Then it keeps three rules, and only eight slides have the twist

  Scenario: Rule without a source
    Given a deck whose fourth slide has no citation
    When the contract gate runs
    Then the deck is blocked and the slide is named

  Scenario: A source that was never given
    Given an outline that cites a source outside the brief
    When the outline is stored
    Then that citation is dropped, so the gate blocks the slide

  Scenario: A rule without a source never reaches the outline approval
    Given a model that leaves a rule without a source, names an unknown one or writes a label that is too long
    When the outline is generated
    Then the model is asked again, and a complete outline is kept
    And when it never cites a source the phase fails and the answer is not cached

  Scenario: No sources to cite
    Given an educational carousel without sources, or whose pages could not be read
    When its workflow is started or its outline is requested
    Then a clear error is raised and no model is called

  Scenario: An outline with missing slides is refused
    Given a model that returns fewer or more slides than the contract
    When the outline is generated
    Then the model is told the right count and asked again

  Scenario: Locale parity
    Given an educational deck in Portuguese
    When it is translated to English
    Then roles, item counts and citations are the same

  Scenario: The citation survives storage
    Given a slide with a citation
    When it is stored, edited and read again
    Then the citation is the same

  Scenario: A stored slide gains its citation
    Given a slide stored without a citation
    When its new copy brings one
    Then the citation is stored, and copy without one keeps it

  Scenario: Other decks do not need citations
    Given a news or point of view deck
    When the contract gate runs
    Then no citation is asked for
    And its stored slides keep the fingerprint they had

  Scenario: Only the insurance profile offers the mode
    Given each deployment
    When an educational carousel is created
    Then the insurance deployment stores it with eight slides
    And the personal deployment refuses it

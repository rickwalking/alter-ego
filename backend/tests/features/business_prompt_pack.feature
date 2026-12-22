Feature: Business prompt pack
  A carousel that a company signs is written by prompts that name no sector and no person.

  Scenario: The pack is not tied to insurance
    Given a fictional retail profile on the business pack
    When its prompts are rendered in every role
    Then they contain no insurance, technology or personal terms

  Scenario: The profile speaks in every writing prompt
    Given a profile with a name and forbidden phrases
    When a writing prompt of the pack is rendered
    Then the name and the phrases are in it

  Scenario: The instructions follow the pack
    Given an outline or slide request of each pack
    When its instructions are built
    Then the business ones hold no instruction written for the personal profile
    And the personal ones are the ones used before

  Scenario: A rule asks for its source
    Given the educational and the news contracts
    When their outline prompts are rendered
    Then only the educational one asks for a citation

  Scenario: The voice guide and the voice score follow the pack
    Given one persona on the business pack and on the personal one
    When its voice guide and its voice score are rendered
    Then the business ones ask for no opinion, first person or personal story
    And the personal ones are the ones used before

  Scenario: A failing slide is rewritten in the voice of its pack
    Given a failing slide of a business carousel
    When its rewrite is asked
    Then the prompt forbids the first person and an invented case
    And it carries the company's voice guide

  Scenario: The company voice never borrows from another author
    Given a business carousel started with the personal persona
    When its voice guide is rendered
    Then the guide holds the style of the company's profile
    And it holds no text, taste or subject of that persona

  Scenario: A company prompt that cannot be rendered stops the work
    Given a business carousel whose profile states no style
    When its voice guide is rendered
    Then an error is raised instead of the personal guide

  Scenario: The shared repair prompts name no sector and no person
    Given the prompts that repair a slide for every pack
    When their files are read
    Then they contain no insurance, technology or personal terms

  Scenario: Every step that judges or repairs uses the carousel's own pack
    Given a business carousel in the content phase or with a failing slide
    When its judge, its fallback judge and its slide fix are built
    Then all of them use the business pack of that carousel

  Scenario: No prompt of a company run holds another author's words
    Given a stored company carousel started with the personal persona, its samples and its corrections
    When its outline, slides, voice scores, repairs, translation and caption are written
    Then no prompt sent to the model names a technology product or that author
    And no prompt holds a sample text or a correction of that author

  Scenario: Every slide is drafted with the company voice guide
    Given a company carousel with or without a stored persona
    When a slide is drafted
    Then the prompt holds the style of the company's profile

  Scenario: A slide type cannot carry instructions
    Given a failing slide whose type is missing or holds a sentence
    When its rewrite is asked
    Then a missing type is accepted and a sentence is refused

  Scenario: A re-drafted slide is translated with the company pack
    Given a company carousel whose slide was drafted again
    When its English copy is made
    Then the prompt is the company's translation prompt

  Scenario: A company review teaches no other author
    Given a company carousel with another author's persona attached
    When the reviewer edits its copy
    Then the edit is not stored for that author
    And an edit on the persona's own carousel still is

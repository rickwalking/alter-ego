Feature: Prompt packs
  The business profile stored on a carousel names the pack its prompts come from.
  The legacy pack is today's prompts; every other pack is strict.

  Scenario: Legacy prompts are untouched
    Given a pedro carousel in each content mode
    When its prompts are rendered
    Then the texts equal the files and versions used before packs

  Scenario: The profile picks the pack
    Given a carousel whose profile names another pack
    When its brief is read
    Then its prompts come from that pack

  Scenario: Missing topic
    Given a carousel on a strict pack with no topic
    When its hook prompt is requested
    Then a typed error names the topic and no model is called

  Scenario: A value the template does not know
    Given a strict prompt
    When it receives a value its capability does not declare
    Then a typed error names the value

  Scenario: Template syntax in a source
    Given a source that contains "{{ secret }}"
    When it is rendered into a strict prompt
    Then it appears as plain text

  Scenario: A source cannot leave its delimiters
    Given a source that contains the closing tag of its block
    When it is rendered into a strict prompt
    Then the block is closed once, at its end

  Scenario: Outside text without delimiters stops startup
    Given a strict prompt that prints a source without the data filter
    When the application starts
    Then startup fails and names the value

  Scenario: The fixed contract uses the profile's pack
    Given a carousel on another pack whose contract has no roles
    When its outline or a slide is drafted
    Then a typed error names the pack and no model is called

  Scenario: An unreadable contract does not fall back to the personal prompts
    Given a carousel whose contract cannot be read
    When its brief is loaded
    Then a personal carousel keeps the fixed path and another pack raises

  Scenario: A chat carousel follows its profile
    Given the chat tool of a deployment
    When it creates a carousel
    Then the personal one keeps its contract and another profile gets its default mode and contract

  Scenario: LinkedIn posts belong to the personal profile
    Given a carousel with every other text already written
    When its distribution is checked
    Then only the personal pack asks for LinkedIn posts

  Scenario: A broken pack stops startup
    Given a pack that is malformed, repeats an entry, points to a missing file or uses an unknown name
    When the application starts
    Then startup fails and names the pack or file

  Scenario: A mode without a prompt
    Given a pack with no prompt for a content mode
    When that prompt is requested
    Then a typed error names the pack and the mode

  Scenario: The trace names the prompt
    Given a prompt rendered from a pack
    When the model is called with it
    Then the Langfuse generation carries the pack, its hash and the file

  Scenario: Profiles can only name shipped packs
    Given the packs this release ships
    When they are compared with the packs a profile may name
    Then the lists are the same

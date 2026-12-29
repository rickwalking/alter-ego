Feature: Companies created from the studio (AE-0801)

  Background:
    Given the owner's installation, with nothing about companies in its settings

  Scenario: A company is created without code
    Given the owner invited somebody
    When the person opens the link and answers the five questions
    Then the person signs in to a studio with their own name and colors
    And their carousels belong to that company and to nobody else

  Scenario: The link is used once
    Given a link that was used
    When somebody opens it or sends the answers again
    Then the answer is the one of a wrong link

  Scenario: A link that no longer works
    Given a link that is too old, was replaced or was taken back
    When somebody opens it
    Then the answer never says which of them it is

  Scenario: The email has a user
    Given an email somebody signs in with
    When the owner invites it, or it got a user after the invitation
    Then it is refused and the link is not used up

  Scenario: Answers that cannot be used
    When the person sends a short password, a wrong color or an unknown answer
    Then nothing is stored and the link still works

  Scenario: The studio is changed later
    Given a studio that was set up
    When its person changes the answers
    Then new carousels use them and older carousels stay as they were

  Scenario: The owner looks at a company
    When the owner chooses the company in the dashboard
    Then the owner works in it, and still has their own material apart

  Scenario: Only the owner manages companies
    When an editor or a company's person asks for the companies
    Then it is refused

  Scenario: The profile is complete whatever the answers
    Given any two colors, dark, light or the same
    When the studio is set up
    Then every slide text can be read and the profile lacks nothing

  Scenario: No text of a company speaks of another trade
    Given a company created in the studio
    When its prompts are written
    Then they name its own subject and neither the owner nor insurance

  Scenario: A company made in the studio gets its whole carousel written
    Given a company created in the studio, that speaks as a company or as a person
    When a carousel of each of its modes goes from the outline to the caption
    Then every step finds its prompts and instructions and every slide has its text

  Scenario: A company made in the studio offers curiosities
    Given a company created in the studio
    When a curiosities carousel is planned and written
    Then each fact names its source and the last slides have the facts to keep

  Scenario: A low slide of a company made in the studio is said again
    Given a slide of such a company that scored under the voice limit
    When its carousel is written
    Then the slide is said again before a person sees it, as a person or as a company

  Scenario: Advice does not become a habit of who signs
    Given a studio that speaks as a person
    When a slide gives advice that comes from a source
    Then the slide speaks to the reader and never says that the person does it

  Scenario: A slide names who published its source
    Given a company created in the studio and sources read on the web
    When its outline is planned
    Then each source says its title and its site next to its text

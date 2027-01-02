Feature: A company that sells insurance publishes only what was checked and approved

  The rules for claims, which are code and no model, read the saved texts again right
  before a post is made. The insurer's approval is given for one exact content, pictures
  included. Whatever cannot be checked does not go out.

  Scenario: Everything is checked and approved
    Given a company with claim rules, its facts, and an approved carousel
    When the insurer's approval of this content is recorded and the carousel is published
    Then it goes out once, on the company's own account

  Scenario: A saved text breaks a claim rule
    Given the approval of the insurer
    When a slide in Portuguese or English, or the caption, promises something the rules refuse
    Then the carousel is not published, and the answer says where the words are

  Scenario: No approval of the insurer
    When a company with claim rules publishes a carousel without it
    Then nothing goes out, now, at a time or by itself

  Scenario: The content changed after the approval
    Given the approval of the insurer
    When a slide, the caption, a picture, the footer or a fact of the company changes
    Then the approval counts no more, until it is given again

  Scenario: The approval is for what the page showed
    Given the content changed after the page was opened
    When the person records the approval
    Then it is refused

  Scenario: The approval is taken back
    When a person withdraws the approval before the post
    Then nothing goes out

  Scenario: The content changes while the post waits
    Given a planned post of an approved content
    When the content or the approval changes before its time
    Then the post fails with the reason, and nothing is sent

  Scenario: The claims cannot be checked
    When the sources of the carousel cannot be read, or a rule breaks
    Then nothing goes out

  Scenario: Facts of the company are missing
    Given the registration, the insurer, or the name or the role of who approves is missing
    When the company publishes
    Then it is refused, and the answer names what is missing

  Scenario: A listed insurer
    Given a company from the settings without a registration or an approval of its standard texts
    Then it is refused, and the answer names both

  Scenario: The approval of another company
    When a person of another company records, reads or withdraws an approval
    Then the carousel does not exist for them

  Scenario: Automatic publishing waits for the insurer
    Given automatic publishing is on
    When a carousel passes the final review
    Then it goes out only after the insurer's approval is recorded

  Scenario: The studio asks about insurance
    When somebody sets a studio up and says that it sells insurance
    Then its carousels get the insurance rules, the official sources and the footer

  Scenario: A no that does not fit
    Given the description clearly speaks of selling insurance
    When the person answers no
    Then nothing is stored and the question is asked again, and a second no counts

  Scenario: A carousel that speaks of selling insurance
    Given a company that said once that it sells none
    When the topic or a text of a carousel speaks of selling insurance
    Then it is not published until the company answers again

  Scenario: A studio that was never asked
    Given a studio from before the question
    Then it may not publish until it answers

  Scenario: The answer changes
    Given a carousel made without the insurance rules
    When the company says later that it sells insurance
    Then that carousel is not published, and the next ones can be

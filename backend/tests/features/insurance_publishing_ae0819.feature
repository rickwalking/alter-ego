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

  Scenario: The proof of the approval
    Given the insurer's answer as a PDF, a PNG or a JPEG of at most 5 MB
    When a person records the approval with it
    Then the file is kept as it came, with its hash, its size, its kind and a cleaned name

  Scenario: No proof, or a file that is none
    When the file is missing, empty, too large, damaged or of another kind, whatever its name says
    Then nothing is recorded, and the answer says why

  Scenario: Open the proof
    When a person who may see the carousel opens the proof
    Then it is sent as a download that is not kept and not shown as a page
    And it stays there when the approval is taken back or counts no more

  Scenario: The proof of another company
    When a person of another company, or nobody signed in, opens the proof
    Then there is no such file for them

  Scenario: The proof is gone
    Given a recorded approval whose file cannot be read any more, or is another one
    Then the approval does not count, and a post that waits is refused with that reason

  Scenario: Recorded too often
    Given a carousel with all the approvals it may have
    When a person records another
    Then it is refused, and the approval that counts stays

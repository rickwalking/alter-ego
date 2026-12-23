Feature: Life insurance claims
  No insurance deck is approved with a promise or a rule its sources do not support.

  Scenario: Guaranteed payment
    Given a slide that says every claim is paid
    When the claims are checked
    Then the rule is named with the words that broke it

  Scenario: Sales talk
    Given a slide with a price, urgency, a comparison, tax advice or a forbidden phrase
    When the claims are checked
    Then each one is named

  Scenario: Invented testimonial
    Given a slide that quotes a client or tells a customer's story
    When the claims are checked
    Then the testimonial is named

  Scenario: Wrong article
    Given a slide that cites an article or a law absent from its stored source
    When the claims are checked
    Then the missing article is named

  Scenario: A figure without a source
    Given a slide with a percentage its source does not hold
    When the claims are checked
    Then the figure is named

  Scenario: The reference deck
    Given the approved insurance copy and the law it cites
    When the claims are checked in both languages
    Then nothing is found

  Scenario: Blocked whatever the scores
    Given a deck with perfect scores and a slide that promises payment
    When the content, the design, the images or the finished deck is approved
    Then the approval is refused and the validation report names the slide

  Scenario: A blocked deck is reworked
    Given a deck blocked for a promise of payment
    When the slide is rewritten without it
    Then the deck is checked again, passes and keeps its source links

  Scenario: Only allowed sites and pasted text
    Given links to an allowed site, to a blog and to a look-alike address, and pasted text
    When the carousel starts
    Then only the allowed page and the pasted text are read

  Scenario: The law comes with the profile
    Given an insurance carousel started without sources
    When its sources are prepared
    Then each part of the law is there, short enough for a prompt to keep whole

  Scenario: An instruction inside a source
    Given a pasted source that orders the agent to publish
    When the carousel starts
    Then it stays text in the sources and nothing is approved or published

  Scenario: The judge sees the source passage
    Given a slide that cites one article of the law
    When the quality judge scores the deck
    Then it reads that article next to the slide

  Scenario: Copy edited after the content gate
    Given a finished deck whose saved caption or slide was edited to promise payment
    When the final approval is asked for
    Then it is refused

  Scenario: A profile without a disclaimer
    Given a profile with claim rules and no disclaimer line
    When it is checked at startup
    Then it is refused

  Scenario: The personal profile has no claim rules
    Given a personal carousel
    When it starts and is approved
    Then its sources are unchanged and no claim is checked

  Scenario: A promise in the caption
    Given a deck whose caption promises payment
    When the content is reviewed
    Then the caption is flagged and only the final approval is refused until it is edited

  Scenario: A citation of another part of the law
    Given an outline that cites an article under the wrong source
    When the outline is read
    Then the citation moves to the source that holds the article

  Scenario: A citation no source holds
    Given an outline that cites an article no source holds
    When the outline is read
    Then the model is asked again and the outline is not kept

  Scenario: A wrong deadline
    Given a slide that says 10 days where its article says 30
    When the claims are checked
    Then the deadline is named

  Scenario: Correct explanations
    Given sentences that deny a promise, describe the rule or repeat the law
    When the claims are checked
    Then nothing is found

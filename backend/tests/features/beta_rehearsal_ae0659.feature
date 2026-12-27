Feature: Beta rehearsal of the insurance deployment

  Scenario: The template draws its own pictures
    Given a carousel of the insurance profile
    When the editor reads its workflow state
    Then the state says that no image will be generated

  Scenario: The slides take generated images
    Given a carousel of the personal profile
    When the editor reads its workflow state
    Then the state says that images are generated, as before

  Scenario: A number keeps its hyphenated word
    Given an English slide title with "30-day" near the end of a line
    When the slide is drawn
    Then "30-day" is never split between two lines

  Scenario: A slide without a text
    Given a slide whose points say everything and whose text is blank
    When the draft goes through the author's voice
    Then the text stays blank and no model is asked

  Scenario: A personal slide without a text
    Given a slide of a personal carousel whose text is blank
    When the draft goes through the author's voice
    Then the model is asked, as before

  Scenario: The company's voice changes the wording only
    Given a slide of the insurance profile
    When it is rewritten in the company's voice
    Then the guide asks for the same facts and adds no advice of its own

  Scenario: The reviewer reads the whole slide against its source
    Given a deck that must cite its sources
    When the quality reviewer scores it
    Then it reads titles and points too, and has longer than a deck without sources

  Scenario: The fix button rewrites a slide the voice check holds
    Given a company's carousel at the content step with a slide under the voice floor
    When the editor asks for the automatic fix
    Then that slide is rewritten and scored again, and it no longer fails

  Scenario: The fix button rewrites a slide the profile's rules hold
    Given a company's slide with a phrase its profile bans and a good voice score
    When the editor asks for the automatic fix
    Then the slide is rewritten without the phrase

  Scenario: A rewrite breaks a rule of the profile
    Given a company's slide whose rewrite has a phrase its profile bans
    When the automatic fix checks the rewrite
    Then it is not saved and the answer says what still fails

  Scenario: The judge gives no score for the rewrite
    Given a company's slide held by its voice score
    When the judge cannot score the rewrite
    Then the answer still reports the slide as held

  Scenario: The judge gives no score for a slide that had a good one
    Given a company's slide held only by a banned phrase
    When the rewrite drops the phrase and the judge cannot score it
    Then the answer reports nothing left on that slide

  Scenario: The fixed carousel can be approved
    Given a company's carousel whose held slide the automatic fix rewrote
    When the editor reads its workflow state
    Then the content review is open again and no slide was drafted anew

  Scenario: The rewrite follows what the judge asked to change
    Given a company's slide held by a low voice score with the judge's notes
    When the automatic fix rewrites it
    Then each attempt reads the notes on the copy it starts from

  Scenario: The rewrite reads the source the slide cites
    Given a company's slide that cites an article
    When the automatic fix rewrites it
    Then the article is in front of the model and outranks the judge's notes

  Scenario: A slide the fix could not save
    Given a company's carousel whose slide still fails after every attempt
    When the editor asks for the automatic fix
    Then the slide keeps its text and the answer says what still fails

  Scenario: A rewrite scores higher and is still under the floor
    Given a company's slide held by its voice score
    When no attempt reaches the floor and one scores at least ten points higher than the slide
    Then that copy is saved, the next fix goes on from it, and the answer says both

  Scenario: A rewrite gains only a few points and is still under the floor
    Given a company's slide held by its voice score
    When no attempt reaches the floor and the best one gains fewer than ten points
    Then the slide keeps its text and its score, and the answer says it still fails

  Scenario: The judge scores one rewrite and not the next
    Given a company's slide whose first rewrite scores higher, still under the floor
    When the judge gives no score for the second rewrite
    Then the first one is saved with its own score

  Scenario: The carousel changed while the models worked
    Given a company's carousel that another request changed during the fix
    When the fix tries to save
    Then nothing is written over that change

  Scenario: The models take too long
    Given a company's carousel whose fix outlasts its time limit
    When the editor asks for the automatic fix
    Then the slides fixed by then are kept and the others are reported as failing

  Scenario: The fix button works in the personal studio
    Given a carousel of the personal profile held by its voice score
    When the editor asks for the automatic fix
    Then the held slide is rewritten and scored again

  Scenario: No check holds the personal carousel
    Given a carousel of the personal profile that passed its checks
    When the editor asks for the automatic fix
    Then no model is asked

  Scenario: A company's carousel past the content step
    Given a company's carousel at the design step
    When the editor asks for the automatic fix
    Then no model is asked

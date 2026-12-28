Feature: Add texts and bullets anywhere on a slide

  Scenario: An added text in the files
    Given a slide with a text and a bullet that a person added
    When the slide is drawn
    Then each lies where it was put, the bullet with its icon, in every language

  Scenario: Nothing added
    Given a slide without added texts
    When it is drawn
    Then the page is the one it always was

  Scenario: Kept with the carousel
    Given added texts in the draft
    When the changes are saved as files
    Then the slide keeps them, and the kind of the slide and its other points stay

  Scenario: Taken away again
    Given a slide with an added text
    When the person deletes it or puts an older version back
    Then nothing of it is left on the slide

  Scenario: Written in one language
    Given an added text that is empty in English
    When the slide is approved
    Then it is held and the text is named

  Scenario: Checked like the others
    Given an added text with a phrase the studio does not allow
    When the slide is checked
    Then the phrase is named at that text

  Scenario: A box over another text
    Given an added text beside another text
    When it gets a box that hides a part of the other one
    Then the slide is held, as if the texts themselves met

  Scenario: In the way
    Given an added text on top of another one
    When the slide is checked
    Then it is named, also when nothing else of the slide was changed

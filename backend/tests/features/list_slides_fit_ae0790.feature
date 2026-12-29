Feature: A list slide fits its page and its points are whole sentences
  A summary or closing slide showed 750 characters above its points, lost its
  heading at the top of the page and had points cut in the middle of a sentence.

  Scenario: The main text of a list slide has a limit
    Given a contract whose summary and closing slides must have points
    When a main text is longer than the limit
    Then the check names it, and the writer and the editor are told the same limit

  Scenario: A contract without points keeps its texts
    Given a contract that asks for no points
    When a summary slide has a long main text
    Then nothing holds it

  Scenario: A list slide with every text at its limit fits the page
    Given a summary slide with four points, all texts as long as allowed
    When the files are made
    Then nothing leaves the page

  Scenario: The export refuses a text that leaves the page at the top
    Given a summary slide whose main text pushes the heading out of the page
    When the files are made
    Then the export is refused and names the slide

  Scenario: The editor refuses to approve a slide that does not fit
    Given a slide nobody changed whose text leaves the page
    When it is approved
    Then the approval is refused and names the slide

  Scenario: A finished carousel keeps its slides
    Given a finished carousel with a slide that does not fit
    When it is approved again without a change
    Then it is not measured

  Scenario: The writer returns the points of a list slide
    Given a news or verdict slide
    When the writer answers with points
    Then the slide has them, in the list of its kind

  Scenario: Only the prompt without a place for points is added to
    Given a slide without a list, or a prompt that already asks for points
    When the prompt of the slide is written
    Then nothing about points is added

  Scenario: Points written into the main text become the list
    Given a main text with a lead-in and points as paragraphs or as "title | text" lines
    When the slide is taken from the writer
    Then the points are the list, the lead-in is the main text and no mark is left

  Scenario: A main text without points stays
    Given a main text of ordinary paragraphs
    When the slide is taken from the writer
    Then it is as written

  Scenario: An outline sentence is never cut into a title
    Given an outline sentence without a colon, a dash or a full stop inside
    When points are made from the outline
    Then it gives no title, and the model is asked for the point with that sentence

  Scenario: Without a model the whole sentence is the point
    Given a summary slide without points and a model that does not answer
    When the texts are repaired
    Then each outline sentence is a point without a title, whole

  Scenario: A repeated heading goes with its line
    Given a main text that opens with the heading in bold and one more word
    When the repeated heading is taken out
    Then the text starts with its next paragraph

  Scenario: An emphasis around leftovers never reaches a slide
    Given a text with an emphasis that holds only punctuation or opens with it
    When the text is repaired
    Then the marks are gone and the words stay

  Scenario: A title that ends on a number is whole
    Given a point called "Inaugurada em 1750", in English "Inaugurated in 1750"
    When the slide is checked
    Then the title is not held as cut in half
    And a title that stops at "Inaugurada em" is

  Scenario: A title that stops before the word it needs is held
    Given a point called "Mexer demais pode" whose text goes on with "Ser um dos vilões"
    And a point called "Dê atenção à"
    When the slide is checked
    Then the title is held as cut in half, in Portuguese and in English

  Scenario: The points are asked for in the voice of the persona
    Given a news or verdict slide of a persona with a way of speaking
    When the writer is asked for the points
    Then the request has the persona's style guide, and says facts and limits stay
    And without a persona nothing about a voice is asked

  Scenario: A low voice score names the points to the correction
    Given a slide with points that is held by its voice score
    When the correction asks for a new text
    Then it asks for the list too, in both languages, with the same facts
    And the points it returns are on the slide and are what the judge reads

  Scenario: A slide held by another check is not asked for its points
    Given a slide with points that fails a check on its main text
    When the correction asks for a new text
    Then nothing about the voice of the points is asked

  Scenario: A corrected point keeps its numbers
    Given a slide held by its voice whose point has a number
    When the new point has another number in one of the languages
    Then that point stays as it was in both languages and the others are new

  Scenario: The number in a title is the number of points
    Given a closing slide called "Antes do próximo pudim, faça estas cinco escolhas"
    When the writer returns four actions
    Then the title says "quatro" before it is translated
    And a number written as a digit or in English is settled the same way

  Scenario: A number about the subject stays
    Given a title with a year, an amount, a range, a number tied to a name, or a cover that announces the carousel
    When the slide is checked and repaired
    Then the number is as written and nothing holds it

  Scenario: A false number holds the slide in each language
    Given a slide with four points whose heading says another number, in Portuguese or in English
    When the slide is checked
    Then the check names the heading and says the true number

  Scenario: The repair writes the true number in both languages
    Given a slide with four points whose two headings say five
    When the slide is repaired
    Then both headings say four, and no point changed

  Scenario: No fact is left out for lack of room
    Given a slide with more facts than points
    When the writer is asked for the points
    Then it is told to join facts that belong together

  Scenario: A closing slide is stored with one list in each language
    Given a closing slide whose translation has its steps, and whose steps were corrected afterwards
    When the slide is written to its row
    Then the row has one list in Portuguese and one in English, under the same name
    And the English one is the corrected one

  Scenario: A row that already has two English lists reads as it is drawn
    Given a finished carousel whose closing slide has an older list beside the drawn one
    When it is opened in the editor
    Then it has one list of steps, the drawn one, and no finding about an empty or repeated text

  Scenario: Saving such a row leaves one list
    Given a finished carousel whose closing slide has an older list beside the drawn one
    When a text of the slide is changed and stored
    Then the row has one list in each language, and an unchanged row is not touched

  Scenario: A really empty point still holds the slide
    Given a closing slide with a step that has no text in one language
    When it is checked
    Then the empty point is named in that language

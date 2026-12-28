Feature: Browsers keep pictures, and small places get small ones (AE-0770)
  Every picture was read from the storage again each time it was shown. An address now
  carries the version of its file, so a browser keeps the picture until it is remade,
  and thumbnails ask for a small copy.

  Rule: What is kept

    Scenario: A picture at its present version is kept for good
      Given a picture and an address with the version it has now
      When the owner asks for it
      Then the browser may keep it for a year without asking again

    Scenario: An old or invented version keeps nothing
      Given a picture that was made again
      When it is asked for at the version it had before, or at an invented one
      Then the present picture is sent
      And the browser has to ask again the next time

    Scenario: Without a version the browser asks each time
      Given an address without a version
      When the browser asks again and names the picture it has
      Then the answer is 304 without the picture

    Scenario: A remade picture is sent again
      Given a browser that has a picture
      When the picture was made again and the browser names the one it has
      Then the new picture is sent

    Scenario: A slide that is made again has a new address
      Given a finished carousel
      When one of its slides is made again
      Then the address of that slide is another one
      And the addresses of the other slides stay

    Scenario: The studio learns which picture each slide has
      Given a finished carousel
      When its owner opens it
      Then it names the version of each slide's picture in each language

  Rule: Who may see it

    Scenario: A private picture never says public
      Given a carousel that is not on the site
      When its owner asks for a picture with and without its version
      Then every answer says private

    Scenario: 304 tells a stranger nothing
      Given a picture somebody has the name of
      When another user or a visitor asks for it with that name
      Then the answer is the refusal they always got

    Scenario: Public pictures stay in shared caches only briefly
      Given a published carousel
      When a visitor asks for a slide at its present version
      Then a shared cache may keep it for five minutes and a browser for a week
      And once the carousel is off the site its page pictures answer 404

    Scenario: Instagram always gets the newest file
      Given the plain address Instagram is given for a slide
      When the slide was made again
      Then that address sends the new JPEG and says to ask each time

  Rule: Small copies

    Scenario: A small copy is made once
      Given a slide that is shown small for the first time by two people at once
      When both ask for the same width
      Then one WebP of that width is made and both get it

    Scenario: A small copy follows its picture
      Given a small copy of a slide
      When the slide is made again, also with an older time
      Then the small copy is made again
      And no other copy is left behind

    Scenario: Other widths are refused
      Given a picture
      When a width that is not offered is asked for
      Then the answer is 422 and nothing is written

    Scenario: A path trick reaches nothing
      Given a file outside the pictures of a carousel
      When an address points to it, or to the folder of the small copies
      Then nothing of it is sent and no small copy is made

    Scenario: A picture that cannot be made small is sent as it is
      Given a file that cannot be read as a picture, or a full disk
      When a small copy is asked for
      Then the file itself is sent and the browser has to ask again

    Scenario: Small copies go away with their picture
      Given a library photo and a blog picture with small copies
      When they are deleted
      Then their small copies are deleted too

    Scenario: The download list names no small copies
      Given a carousel with small copies
      When its files are listed
      Then no small copy is among them

---
name: Repair a breakdown
does: from a report to a repair that holds
starts: something stopped working, but nobody is stuck
ends: the cause is gone, a test watches it, and it was seen working where it broke
---
# Repair a breakdown

If somebody is stuck now, or data is in danger, take the course emergency first.

## 1. See it break
- By: team
- Changes: nothing

Make it happen again and keep what it shows. If it will not happen again, say what was tried. Do not guess a repair.

## 2. Repair
- By: team

Make a copy first. Look for the cause, not for the place where it shows, then look for the same fault elsewhere. Write a test that fails before and passes after.

## 3. Review
- By: reviewer
- Next: Repair, when a snag is raised
- Next: Gate, when no snag is left

Would this test pass even without the repair?

## 4. Gate
- By: gate
- Next: Repair, when it refuses
- Next: Back in service, when it says done

## 5. Back in service
- By: lead
- Asks: the person, only if it cannot be undone, costs money or reaches a customer
- Next: See it break, when it still does not work for real
- Next: end, when it was seen working where it broke

Know how to go back before you start.

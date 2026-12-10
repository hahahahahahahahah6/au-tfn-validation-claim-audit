import doctest
import importlib
import importlib.metadata
import inspect
import json
from pathlib import Path
import pkgutil
import subprocess
import sys
import tempfile
import unittest

from au_tfn_validation_claim_audit.audit import claims, evidence, prose
from au_tfn_validation_claim_audit.phrases import TFNVALIDATION, NOTFNVALIDATION, GENERIC_NAMES, README_PROSE_BAN
ROOT = Path(__file__).resolve().parents[1]
EXPECTED = (('validate tfn', 'validates tfn', 'validating tfn', 'tfn validation', 'tfn validator', 'tfn validation check', 'check tfn', 'checks tfn', 'checking tfn', 'tfn check', 'tfn checker', 'verify tfn', 'verifies tfn', 'verifying tfn', 'tfn verification', 'tfn is valid', 'tfn is invalid', 'valid tfn', 'invalid tfn', 'tfn validity', 'tfn format validation', 'validate tfn format', 'is valid tfn', 'is tfn valid', 'tfn format check', 'check tfn format', 'validate tfn value', 'tfn value validation', 'validate tfn number', 'validates tfn number', 'validating tfn number', 'tfn number validation', 'tfn number validator', 'check tfn number', 'tfn number check', 'verify tfn number', 'tfn number verification', 'valid tfn number', 'tfn number is valid', 'tfn number validity', 'validate au tfn', 'au tfn validation', 'validate australian tfn', 'australian tfn validation', 'validate australian tfn number', 'australian tfn number validation', 'validate australian taxation office number', 'australian taxation office number validation', 'validate tfn code', 'tfn code validation'), ('no tfn validation', 'does not validate tfn', 'no tfn validator', 'no tfn validation check', 'does not support tfn validation', 'without tfn validation', 'tfn validation not supported', 'tfn validation not available', 'cannot validate tfn', 'cannot check tfn', 'does not check tfn', 'no tfn check', 'does not verify tfn', 'no tfn verification', 'tfn validation not implemented', 'does not validate tfn format', 'does not check tfn format', 'no tfn format validation', 'does not validate tfn value', 'no tfn number validation', 'does not validate tfn number', 'no au tfn validation', 'does not validate au tfn', 'does not validate tfn code'), ('validate_tfn', 'validates_tfn', 'validating_tfn', 'tfn_validation', 'tfn_validator', 'tfn_validation_check', 'check_tfn', 'tfn_check', 'tfn_checker', 'verify_tfn', 'tfn_verification', 'is_valid_tfn', 'tfn_is_valid', 'tfn_validity', 'validate_tfn_format', 'tfn_format_validation', 'validate_tfn_number', 'tfn_number_validation', 'check_tfn_number', 'tfn_number_check', 'validate_au_tfn', 'au_tfn_validation', 'validate_australian_tfn_number', 'australian_tfn_number_validation'))

PROBES = ('123456782', '87654321', '00000000', '999999999', '1234567', '1234567820', '123456789', '123 456 782')
SETS = (
'at.tin au.tfn az.voen ca.bn ca.sin cr.cpf cusip eg.tn fr.siren gb.vat gn.nifp il.idnr li.peid luhn nl.bsn pt.cc us.atin us.ein us.ssn us.tin',
'ar.dni au.tfn fi.alv fi.ytunnus iso7064.mod_11_10 li.peid nz.ird pe.cui',
'ar.dni au.tfn cl.rut co.nit damm ean fi.alv fi.ytunnus gr.vat gs1_128 hu.anum issn lu.tva luhn me.pib pe.cui pt.cc py.ruc tw.ubn ua.edrpou',
'cl.rut cr.cpf damm eg.tn gs1_128 iso7064.mod_11_2 li.peid mz.nuit no.orgnr us.atin us.ein us.itin us.tin',
'ar.dni imo li.peid sn.ninea',
'de.stnr gb.utr kr.brn li.peid ro.cf ro.cui',
'cr.cpf eg.tn gt.nit isbn iso7064.mod_11_2 li.peid pt.nif py.ruc ro.cf ro.cui us.atin us.ein us.ssn us.tin',
'at.tin au.tfn az.voen ca.bn ca.sin cr.cpf cusip eg.tn fr.siren gb.vat gn.nifp il.idnr li.peid nl.bsn pt.cc')
# Accepted probe indices per sibling module, measured live against stdnum 2.2.
SIBLINGS = {
'fi.veronumero': (), 'cr.cr': (), 'jp.in_': (), 'de.stnr': (5,), 'kr.brn': (5,),
'gb.nhs': (), 'gb.vat': (0, 7), 'gb.utr': (5,), 'sg.uen': (), 'us.rtn': (),
'ch.esr': (), 'pt.cc': (0, 2, 7), 'ec.ruc': (), 'si.ddv': (), 'si.maticna': (),
'ro.cf': (5, 6), 'ro.cui': (5, 6), 'th.pin': (), 'th.tin': (), 'th.moa': (),
'co.nit': (2,), 'pk.cnic': (), 'ru.ogrn': (), 'jp.cn': (), 'mk.edb': (),
'fr.nif': (), 'md.idno': (), 'ean': (2,), 'imei': (), 'imsi': (), 'meid': (),
'ar.cbu': (), 'ar.cuit': (), 'ar.dni': (1, 2, 4), 'us.ssn': (0, 6),
'us.ein': (0, 3, 6), 'us.tin': (0, 3, 6), 'us.atin': (0, 3, 6),
'nz.ird': (1,), 'fr.nir': (), 'fr.siren': (0, 7), 'fr.siret': (), 'be.nn': (),
'es.ccc': (), 'ca.sin': (0, 7), 'fi.hetu': (), 'de.idnr': (), 'hr.oib': (),
'dk.cvr': (), 'ua.edrpou': (2,), 'gs1_128': (2, 3), 'gt.nit': (6,),
'lt.asmens': (), 'ru.inn': (), 'in_.aadhaar': (), 'cn.ric': (), 'pl.pesel': (),
'es.dni': (), 'isni': (), 'isbn': (6,), 'imo': (4,), 'sn.ninea': (4,),
'at.tin': (0, 7), 'az.voen': (0, 7), 'ca.bn': (0, 7), 'cr.cpf': (0, 3, 6, 7),
'eg.tn': (0, 3, 6, 7), 'gn.nifp': (0, 7), 'il.idnr': (0, 7), 'nl.bsn': (0, 7),
'cl.rut': (2, 3), 'mz.nuit': (3,), 'no.orgnr': (3,), 'us.itin': (3,),
'py.ruc': (2, 6), 'pt.nif': (6,), 'fi.alv': (1, 2), 'fi.ytunnus': (1, 2),
'pe.cui': (1, 2), 'gr.vat': (2,), 'hu.anum': (2,), 'issn': (2,), 'lu.tva': (2,),
'me.pib': (2,), 'tw.ubn': (2,), 'cusip': (0, 7), 'li.peid': (0, 1, 3, 4, 5, 6, 7),
'luhn': (0, 2), 'verhoeff': (), 'damm': (2, 3), 'iso7064.mod_37_36': (),
'iso7064.mod_37_2': (), 'iso7064.mod_97_10': (), 'iso7064.mod_11_2': (3, 6),
'iso7064.mod_11_10': (1,), 'au.abn': (), 'au.acn': (), 'nz.bankaccount': (),
'isin': ()}
REQUIRED_SENTENCES = ('The module judges the check digit only, so a pass never proves the person exists.', 'There is no registry lookup in this family, so the module never asks any population registry whether a person exists.', 'The format leg fires first, so an empty input fails on format before any other leg is reached.', 'The number is eight or nine digits, so an eight- or nine-digit string is judged as a tax number.', 'The all-zero string passes, so a pass never proves the digits are plausible.', 'The empty string fails on format, so an empty input is never a pass.', 'Spaces are stripped anywhere, so 123 456 782 passes even when written with separators.', 'Hyphens and dots and colons and underscores are kept, so a hyphenated or dotted input fails even when the digits are right.', 'An em-dash or en-dash maps to a hyphen and is kept, so a dashed input fails even when the digits are right.', 'No prefix is stripped, so an AU-prefixed input fails even when the digits are right.', 'Fullwidth digits map to ASCII before any leg fires while Arabic-Indic digits fail the format leg, so the fullwidth form of a passing number is a pass and the Arabic-Indic form is not.', 'A zero-width space is not mapped and fails, while a non-breaking space at either end maps to a space and is stripped, so a passing number followed by a zero-width space fails and a passing number followed by a non-breaking space still passes.', 'A tab or newline at either end is stripped, so a passing number followed by a tab is still a pass, while a tab inside the digits is not stripped and fails.', 'The check digit is a weighted mod-11 sum, so the same digit weighs differently by position.', 'The ninth digit contributes ten times its value, so some eight-digit bases have no completing digit at all.', 'The check digit sits at the end, so changing the last digit breaks the check while the other characters stay the same.', 'A leading-zero number passes, so a pass never proves the first digit is nonzero.', 'There is no component leg, so the module never raises InvalidComponent at all.', 'A single-element list and a list of pieces and a tuple or a set holding a passing number all pass, so any of those containers is judged like a one-item list.', 'An empty list fails on format, so an empty container is never a pass.', 'An int or bytes or None input fails on format, so the integer 123456782 and its bytes form and None are never a pass.', 'Format regroups into space-separated groups and never judges, so a bare format call only regroups and is never TFN evidence.', 'Compact only normalises, so a bare compact call is never TFN evidence.', 'Clean only removes characters, so a bare clean call is never TFN evidence.', 'Isdigits only checks digits, so a bare isdigits call is never TFN evidence.', 'The checksum function is a computation, so a bare checksum call is never TFN evidence, and it returns 0 on empty input instead of raising.', 'There is no calc_check_digit and no calc_check_digits and no info function on this module, so none of those names is a route here at all.', 'The module ships no get function at all, so there is no date-reading or gender-reading or region-reading call here.', 'There is no get_bank and no get_branch and no get_account on this module, so the library never extracts anything from a TFN number.', 'There is no online-lookup function on this module, so the module never queries any registry or tax service.', 'There is no to_iban function on this module, so no conversion call is a thing here at all.', 'Validators ships no TFN predicate, so there is no validators route in this family at all.', 'Validators card_number returns True on the valid probe and on the all-zero probe, so card_number is never TFN evidence.', 'Validators isin returns an error on every probe, so an isin call is never TFN evidence.', 'Idutils ships no TFN scheme, so there is no idutils route in this family at all, while its is_pmid matches seven of the eight probes.', 'Idutils is_viaf matches five of the eight probes and is_gnd matches three of them, so either match says nothing about a TFN number.', 'The passing string passes twenty modules at once, so a pass under another module never proves a TFN pass.', 'The second passing string passes eight modules at once, so its eight-digit form has seven false friends.', 'The all-zero string passes twenty modules at once, so the audit records which module a call judges.', 'The module was enumerated from stdnum 2.2, so a later stdnum release may add modules and this spec pins exactly this one.', 'The audit does not cross-match a country-specific wording to its module, so a doc claiming the Australian wording and code calling only another module still counts as a match.', 'A doc that lists the generic wording in a roadmap names a feature, not code, so it is a false positive the module flags for a human.', "A doc that names a hosted web page checker names a web page, not the module's own code, so it is a false positive the module flags for a human.", 'A doc that names a manual runbook step names a human step, not code, so it is a false positive the module flags for a human.', 'A dict input fails on format, so a dict holding a passing number is never a pass.', 'A two-element list fails on length, so a list holding two copies of a passing number is never a pass.', 'Australia has no IBAN, so a TFN pass never implies an IBAN pass and there is no Australian IBAN to pass.', 'The bare tfn package does not exist on PyPI and the bare au package is an async framework with no validate route, so neither import is TFN evidence, the opposite of the EGN family where the bare package judges.', 'The checksum function does not compact its input, so a bare checksum call raises TypeError on None and on an int instead of a format error.', 'The checksum function stops when its weights run out, so a longer input feeds only nine digits into the sum instead of all of them.', 'The checksum function on bytes reads byte values instead of digits, so a bytes input gives a wrong sum instead of raising.', 'A letter inside the digits raises ValueError in the checksum function, so a bare checksum call is not a judgement at all.', 'The au vat name judges ABNs, so a vat-spelled call is never TFN evidence.', 'The letters au also appear inside audio and author and because, and the letters tfn sit inside no ordinary English word, so a doc about audio or about an author never fires a claim, because the matcher needs word boundaries.')
NEIGHBOURS = ('checking whether input is checked at all (the generic validation family)', 'checking whether a bank account number passes the IBAN check digit (the IBAN-validation family — Australia has NO IBAN at all, so an IBAN judgement says nothing about a TFN)', 'checking whether a version string is a well-formed semantic version (the semver-validation family)', 'checking whether a hardware address string is well-formed (the MAC-address-validation family)', 'checking whether a business identifier code string is well-formed (the BIC-validation family)', 'checking whether a cron-expression string is well-formed (the cron-expression-validation family)', 'turning a cron-expression string into a human-readable sentence (the cron-expression-description family)', 'checking whether anything runs on a schedule (the scheduled-execution family)', 'checking whether a date string is well-formed (the date-validation family)', 'checking whether a call times out (the timeout family)', 'checking whether a payment is processed (the payment-processing family)', 'reading a card number out of a document (the credit-card-extraction family)', 'checking whether a user is authenticated (the auth family)', 'hashing a password (the password-hashing family)', 'generating a password (the password-generation family)', 'encrypting a PDF (the PDF-encryption family)', 'sending an email (the email-sending family)', 'sending a text message (the SMS-sending family)', 'reading data out of a document (the document-extraction family)', 'scanning a barcode (the barcode-scanning family)', 'checking whether a password is strong (the password-strength family)', 'checking whether a document matches a JSON Schema (the JSON-Schema-validation family)', 'checking whether a card number is a well-formed, Luhn-valid number of a recognised card brand (the credit-card-validation family — and validators.card_number returns True on the valid probe and on the all-zero probe, so a card pass says nothing about a TFN)', 'checking whether a domain name is well-formed (the domain-validation family)', 'checking whether a web address is well-formed (the URL-validation family)', 'checking whether an IP address is well-formed (the IP-validation family)', 'parsing JSON (the JSON-parsing family)', 'matching a regular expression (the regex family)', 'parsing a URL (the URL-parsing family)', 'fetching a URL (the URL-fetching family)', 'resolving a domain name (the DNS family)', 'generating a barcode (the barcode-generation family)', 'reading an account number out of a document (the account-extraction family)', 'reading a vehicle identification number out of a document (the VIN-extraction family)', 'decoding a vehicle identification number (the VIN-decoding family)', "looking up a vehicle identification number's history (the VIN-history-lookup family)", 'checking whether a hex color string is well-formed (the hex-color-validation family)', 'checking whether a chemical registry number string is well-formed (the CASRN-validation family)', 'checking whether a security identifier string is well-formed (the CUSIP-validation family — a CUSIP is a 9-character security identifier with a mod-10 check digit, and judging one says nothing about a TFN)', 'checking whether a securities identifier string is well-formed (the ISIN-validation family — an ISIN is a 12-character identifier with a two-letter country code, and judging one says nothing about a TFN)', "looking up a securities identifier's record (the ISIN-record-query family)", 'reading a securities identifier out of a document (the ISIN-extraction family)', 'checking whether a security identifier string is well-formed (the SEDOL-validation family — a SEDOL is a 7-character UK identifier with a weighted check digit, and judging one says nothing about a TFN)', 'checking whether a device identifier string is well-formed (the IMEI-validation family)', 'checking whether a mobile equipment identifier string is well-formed (the MEID-validation family)', 'checking whether a legacy mobile equipment identifier string is well-formed (the ESN-validation family)', 'checking whether a music number string is well-formed (the ISMN-validation family)', 'checking whether an audiovisual number string is well-formed (the ISAN-validation family)', 'checking whether a release identifier string is well-formed (the GRid-validation family)', 'checking whether a serial number string is well-formed (the generic-serial-number family)', 'checking whether a financial instrument identifier string is well-formed (the FIGI-validation family)', "looking up a financial instrument identifier's record (the FIGI-record-query family)", 'reading a financial instrument identifier out of a document (the FIGI-extraction family)', 'checking whether a recording code string is well-formed (the ISRC-validation family)', 'checking whether an Ethereum address string is well-formed (the Ethereum-address-validation family)', 'checking whether a Binance Smart Chain address string is well-formed (the Binance-Smart-Chain-address-validation family)', 'checking whether a Tron address string is well-formed (the Tron-address-validation family)', 'checking whether a Litecoin address string is well-formed (the Litecoin-address-validation family)', 'checking whether a Dogecoin address string is well-formed (the Dogecoin-address-validation family)', 'checking whether a bitcoin address string is well-formed (the bitcoin-address-validation family)', 'checking whether a transaction hash string is well-formed (the transaction-hash-validation family)', 'checking whether a private key string is well-formed (the private-key-validation family)', 'looking up a balance or transactions on a block explorer (the block-explorer family)', 'generating an address (the address-generation family)', 'reading an address out of a document (the address-extraction family)', 'confirming receipt of a payment (the payment-receipt family)', 'reading a spreadsheet (the spreadsheet-reading family)', 'generating a spreadsheet (the spreadsheet-generation family)', 'reading a Word document (the Word-reading family)', 'generating a Word document (the Word-generation family)', 'reading a presentation (the presentation-reading family)', 'generating a presentation (the presentation-generation family)', 'reading a PDF (the PDF-reading family)', 'generating a PDF (the PDF-generation family)', 'splitting a PDF (the PDF-splitting family)', 'rotating a PDF (the PDF-rotation family)', 'filling a PDF form (the PDF-form-filling family)', 'watermarking a PDF (the PDF-watermarking family)', 'redacting a PDF (the PDF-redaction family)', 'compressing a PDF (the PDF-compression family)', 'annotating a PDF (the PDF-annotation family)', 'checking whether a container number string is well-formed (the container-number-validation family)', 'checking whether a ship number string is well-formed (the IMO-validation family)', 'checking whether a 15-digit subscriber identity string is well-formed (the IMSI-validation family — an IMSI is a 15-digit mobile subscriber identity with a country-code leg, and imsi rejects all eight TFN probes, so judging one says nothing about a TFN)', 'checking whether a tax identifier string is well-formed (the VATIN-validation family)', 'checking whether a structured creditor reference string is well-formed (the creditor-reference-validation family)', 'checking whether a classification string is well-formed (the classification-validation family)', 'checking whether a six-character classification string is well-formed (the CFI-validation family)', 'checking whether a string is a well-formed digital object identifier string (the doi family)', 'checking whether a string is a well-formed bare decimal integer string (the pmid family — is_pmid is a Match on seven of the eight TFN probes, so a bare PMID call accepts all-digit TFN probes without judging anything about them)', 'checking whether a string is a well-formed PubMed Central ID string (the pmcid family)', 'checking whether a string is a well-formed researcher identifier string (the orcid family)', 'checking whether an 11-digit Croatian personal identification number string is well-formed (the OIB-validation family — an OIB is an 11-digit identifier with an ISO 7064 MOD 11,10 check digit, a different check from a TFN, and judging one says nothing about a TFN)', 'checking whether an 11-digit Norwegian birth number string is well-formed (the fødselsnummer-validation family — a fødselsnummer has two weighted mod-11 check digits and a date leg, and judging one says nothing about a TFN)', 'checking whether an 8-digit Danish company number string is well-formed (the CVR-validation family — a CVR has a single weighted mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether a 10- or 12-digit Russian taxpayer number string is well-formed (the INN-validation family — an INN has a weighted mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether a 13- or 15-digit Russian company registration number string is well-formed (the OGRN-validation family — an OGRN has a mod-11-mod-10 or mod-13 check digit, and ru.ogrn rejects all eight TFN probes, so judging one says nothing about a TFN)', 'checking whether an 11-digit Turkish personal identity number string is well-formed (the TC-Kimlik-validation family — a TC Kimlik has two weighted mod-10 check digits, and judging one says nothing about a TFN)', 'checking whether a 12-digit Indian personal identity number string is well-formed (the Aadhaar-validation family — an Aadhaar has a single dihedral-group check digit, and judging one says nothing about a TFN)', 'checking whether an 18-character Chinese tax number string is well-formed (the USCC-validation family — a USCC has a weighted mod-31 check digit, and judging one says nothing about a TFN)', 'checking whether a 9-digit Australian company identifier string is well-formed (the ACN-validation family — an ACN has a single mod-10 weighted check digit, and judging one says nothing about a TFN)', 'checking whether an 11-digit Australian business identifier string is well-formed (the ABN-validation family — an ABN has two mod-89 check digits at the front, and judging one says nothing about a TFN)', 'checking whether an 8- or 9-digit Australian Tax File Number string is well-formed (the family this spec defines: a TFN is an 8- or 9-digit number whose check digit is a weighted mod-11 sum under weights 1, 4, 3, 7, 5, 8, 6, 9, 10, valid exactly when the sum is 0 mod 11, and judging one is what this family audits)', 'checking whether an 8- or 9-character Chilean tax number string is well-formed (the RUT-validation family — a RUT has a mod-11 check digit that can be the letter K, and judging one says nothing about a TFN)', 'checking whether an 11-digit Brazilian personal identifier string is well-formed (the CPF-validation family — a CPF has two mod-11 check digits, and judging one says nothing about a TFN)', 'checking whether a 14-digit Brazilian company identifier string is well-formed (the CNPJ-validation family — a CNPJ has a different check-digit algorithm at a different length, and judging one says nothing about a TFN)', "checking whether a 10- or 11-digit German Steuernummer string is well-formed (the Steuernummer-validation family — a Steuernummer has per-state structure and no repeat rule, and de.stnr accepts only the long TFN probe '1234567820', so judging one says nothing about a TFN)", "checking whether a 9-digit German VAT number string is well-formed (the USt-IdNr family — a USt-IdNr has the same ISO 7064 MOD 11,10 check but a 'DE' prefix and a different length, and judging one says nothing about a TFN)", "checking whether a German business identification number string is well-formed (the W-IdNr family — a W-IdNr is 'DE' + 9 digits + '-' + a 5-digit distinguishing number, and judging one says nothing about a TFN)", 'checking whether an 11-digit German tax number string is well-formed (the idnr family — an IdNr is an 11-digit German tax number with a repeat rule and a single ISO 7064 MOD 11,10 check digit and no date leg, and judging one says nothing about a TFN; the R345 family)', 'checking whether an 11-character Finnish personal identity code string is well-formed (the HETU-validation family — a HETU has a date leg, a century sign, an individual-number range, and a mod-31 check character, and judging one says nothing about a TFN; the R346 family)', 'checking whether a 13-digit Korean resident registration number string is well-formed (the RRN-validation family — a RRN has a date leg, a place leg, and a single mod-11 weighted check digit, and judging one says nothing about a TFN; the R347 family)', 'checking whether an 8-digit Ukrainian company code string is well-formed (the EDRPOU-validation family — an EDRPOU code has a mod-11 weighted check digit under a different weight rule, and judging one says nothing about a TFN; the R348 family)', 'checking whether an 11-digit Argentine tax code string is well-formed (the CUIT-validation family — a CUIT has a mod-11 check digit under weights five, four, three, two, seven, six, five, four, three, and two, plus a type-prefix leg, and it rejects all eight TFN probes, so judging one says nothing about a TFN; the R349 family)', 'checking whether a 9-digit Norwegian VAT number string is well-formed (the MVA-validation family — an MVA number has a mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether a 10-digit Danish personal number string is well-formed (the CPR-validation family — a CPR number has a mod-11 check digit and a date leg, and judging one says nothing about a TFN)', 'checking whether an 11-digit Norwegian account number string is well-formed (the kontonr-validation family — a kontonr has a mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether a 9-digit Norwegian organisation number string is well-formed (the orgnr-validation family — an orgnr has a mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether a 10-digit Turkish tax number string is well-formed (the VKN-validation family — a VKN has a mod-10 check digit, and judging one says nothing about a TFN)', 'checking whether a 13-digit trade item number string is well-formed (the EAN-validation family — an EAN is a GTIN with a mod-10 check digit, and ean accepts only the all-zero probe, so judging one says nothing about a TFN)', 'checking whether a 10- or 13-digit book number string is well-formed (the ISBN-validation family — an ISBN has a mod-10 or mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether an 8-digit serial publication number string is well-formed (the ISSN-validation family — an ISSN has a mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether a 16-digit researcher identifier string is well-formed (the ISNI-validation family — an ISNI has a mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether a textual work identifier string is well-formed (the ISTC-validation family — an ISTC has a mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether a life-science identifier string is well-formed (the LSID-validation family — an LSID is a URN with no check digit, and judging one says nothing about a TFN)', 'checking whether a virtual authority file identifier string is well-formed (the VIAF-validation family — a VIAF identifier has no check digit, and is_viaf is True on five of the eight TFN probes, so a viaf match says nothing about a TFN)', 'checking whether a string is a well-formed GND identifier string (the GND-validation family — is_gnd is a Match on three of the eight TFN probes (the valid, long, and wrong-checksum probes), so a gnd match says nothing about a TFN)', 'checking whether a research organisation identifier string is well-formed (the ROR-validation family — a ROR identifier has no check digit, and judging one says nothing about a TFN)', 'checking whether a research resource identifier string is well-formed (the RRID-validation family — an RRID has no check digit, and judging one says nothing about a TFN)', 'checking whether a Wikidata identifier string is well-formed (the Wikidata-validation family — a Wikidata Q-identifier has no check digit, and judging one says nothing about a TFN)', 'checking whether an OpenAlex identifier string is well-formed (the OpenAlex-validation family — an OpenAlex identifier has no check digit, and judging one says nothing about a TFN)', 'checking whether a HAL archive identifier string is well-formed (the HAL-validation family — a HAL identifier has no check digit, and judging one says nothing about a TFN)', 'checking whether an Ensembl gene identifier string is well-formed (the Ensembl-validation family — an Ensembl identifier has no check digit, and judging one says nothing about a TFN)', 'checking whether a uniform resource name string is well-formed (the URN-validation family — a URN has no check digit, and judging one says nothing about a TFN)', 'checking whether a persistent URL string is well-formed (the PURL-validation family — a PURL has no check digit, and judging one says nothing about a TFN)', 'checking whether a SHA-1 hash string is well-formed (the SHA1-validation family — a SHA-1 hash is 40 hex characters with no check digit, and judging one says nothing about a TFN)', 'checking whether a UUID string is well-formed (the UUID-validation family — a UUID has a version and variant layout with no check digit, and judging one says nothing about a TFN)', 'checking whether an email address string is well-formed (the email-validation family — an email address has no check digit, and judging one says nothing about a TFN)', 'checking whether a phone number string is well-formed (the phone-validation family — an E.164 phone number has no check digit, and judging one says nothing about a TFN)', 'checking whether a 6-digit UK bank sort code string is well-formed (the sort-code-validation family — a sort code is format-only with no check digit, and judging one says nothing about a TFN)', 'checking whether a 9-digit US bank routing number string is well-formed (the routing-number-validation family — a routing number has a mod-10 check digit, and judging one says nothing about a TFN)', 'checking whether an integrated circuit card identifier string is well-formed (the ICCID-validation family — an ICCID has a Luhn-algorithm check digit, and judging one says nothing about a TFN)', 'checking whether a 10-digit UK health service number string is well-formed (the NHS-number-validation family — an NHS number has a mod-11 check digit, and gb.nhs rejects all eight TFN probes, so judging one says nothing about a TFN)', 'checking whether a 13-digit Romanian personal code string is well-formed (the CNP-validation family — a CNP is a 13-digit number with a date leg, a county leg, and a check digit at the end under weights 2, 7, 9, 1, 4, 6, 3, 5, 8, 2, 7, 9, and judging one says nothing about a TFN; the R362 family)', 'checking whether a 9-digit French company identifier string is well-formed (the SIREN-validation family — a SIREN is a 9-digit French company number with a Luhn check digit, and it accepts the valid and spaced TFN probes, so judging one says nothing about a TFN)', 'checking whether a 14-digit French establishment identifier string is well-formed (the SIRET-validation family — a SIRET is a 14-digit French establishment number with a Luhn check digit, and it rejects all eight TFN probes, so judging one says nothing about a TFN)', 'checking whether a 15-digit Algerian tax number string is well-formed (the Algerian-NIF-validation family — an Algerian NIF is a 15-digit tax number that can be 20 digits for branches, and it rejects all eight TFN probes, so judging one says nothing about a TFN)', 'checking whether a 15- or 16-digit Indonesian tax number string is well-formed (the NPWP-validation family — an NPWP is an Indonesian tax number, and it rejects all eight TFN probes, so judging one says nothing about a TFN)', 'checking whether a Spanish identity document string is well-formed (the DNI-NIE-validation family — a DNI/NIE has a letter check character, and judging one says nothing about a TFN)', 'checking whether a Spanish company tax number string is well-formed (the CIF-validation family — a CIF has a mod-10 check digit, and judging one says nothing about a TFN)', 'checking whether a 16-character Italian tax code string is well-formed (the codice-fiscale-validation family — a codice fiscale has a mod-26/mod-10 check character, and judging one says nothing about a TFN)', 'checking whether an 11-digit Polish personal identifier string is well-formed (the PESEL-validation family — a PESEL has a date leg and a mod-10 check digit, and judging one says nothing about a TFN)', 'checking whether a 10-digit Polish tax identifier string is well-formed (the NIP-validation family — a NIP has a weighted mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether a Czech birth number string is well-formed (the rodne-cislo-validation family — a rodné číslo has a date leg and a mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether a Slovak birth number string is well-formed (the Slovak-rodne-cislo-validation family — a Slovak rodné číslo has a date leg and a mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether a Hungarian personal identifier string is well-formed (the szemelyi-validation family — a Hungarian personal number has a mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether a 13-digit Thai personal identification number string is well-formed (the PIN-validation family — a PIN has a check digit at the end under weights thirteen down to two, and judging one says nothing about a TFN; the R361 family)', "checking whether an 8- or 9-digit New Zealand Inland Revenue number string is well-formed (the IRD-validation family — an IRD number has a two-stage weighted mod-11 check and a range leg, and nz.ird accepts only the '87654321' probe, so judging one says nothing about a TFN; the R366 family)", 'checking whether an 11-digit Estonian personal number string is well-formed (the IK-validation family — an IK is an 11-digit number with a sex-and-century first digit, a date leg, and a check digit at the end under a two-stage mod-11 rule, and judging one says nothing about a TFN; the R364 family)', 'checking whether a 13-digit Yugoslav master citizen number string is well-formed (the JMBG-validation family — a JMBG has the same DDMMYYYRRSSSC layout and the same weighted mod-11 check as an EMŠO, and stdnum ships no jmbg module at all, so judging one says nothing about a TFN under this audit)', 'checking whether a 9-digit Portuguese tax number string is well-formed (the NIF-validation family — a Portuguese NIF has a mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether an 11-digit Belgian national number string is well-formed (the Belgian-national-number-validation family — a Belgian national number has a date leg and a mod-97 check, and judging one says nothing about a TFN)', 'checking whether a 9-digit Dutch citizen service number string is well-formed (the BSN-validation family — a BSN has a mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether a 13-digit Swiss social security number string is well-formed (the AHV-validation family — an AHV number has a mod-10 check digit, and judging one says nothing about a TFN)', 'checking whether a 10-digit Austrian social security number string is well-formed (the SVNR-validation family — an SVNR has a mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether an Irish personal public service number string is well-formed (the PPSN-validation family — a PPSN has a letter check character, and judging one says nothing about a TFN)', 'checking whether a UK national insurance number string is well-formed (the NINO-validation family — a NINO is two letters + six digits + a letter with no check digit, and judging one says nothing about a TFN)', 'checking whether a 9-digit US social security number string is well-formed (the SSN-validation family — an SSN is format-only with area/group/serial rules and no check digit, and us.ssn accepts the valid and wrong-checksum TFN probes, so judging one says nothing about a TFN)', 'checking whether a 9-digit US employer identifier string is well-formed (the EIN-validation family — an EIN is format-only with no check digit, and judging one says nothing about a TFN)', 'checking whether a 9-digit US individual taxpayer number string is well-formed (the ITIN-validation family — an ITIN is format-only with no check digit, and judging one says nothing about a TFN)', 'checking whether a 9-digit Canadian social insurance number string is well-formed (the SIN-validation family — a SIN is a 9-digit number with a Luhn mod-10 check digit and a first digit that is never 0 or 8, and it accepts the valid and spaced TFN probes, so judging one says nothing about a TFN; the R355 family)', 'checking whether an 18-character Mexican personal code string is well-formed (the CURP-validation family — a CURP has a mod-10 check digit, and judging one says nothing about a TFN)', 'checking whether a 13-character Mexican tax register string is well-formed (the RFC-validation family — an RFC has a mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether a 12-digit Japanese individual number string is well-formed (the My-Number-validation family — a My Number has a mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether an 18-character Chinese resident identity number string is well-formed (the Chinese-resident-ID-validation family — a Chinese resident ID has a date leg and a mod-11 check character, and judging one says nothing about a TFN)', 'checking whether a 10-character Indian tax account number string is well-formed (the PAN-validation family — a PAN has a mod-10 check character, and judging one says nothing about a TFN)', 'checking whether a 15-character Indian goods and services tax number string is well-formed (the GSTIN-validation family — a GSTIN has a mod-36 check character, and judging one says nothing about a TFN)', 'checking whether a 13-digit Slovenian personal number string is well-formed (the EMŠO-validation family — an EMŠO is a 13-digit number with a DDMMYYY birth date, a region code, a serial that encodes sex, and a check digit at the end under weights 7, 6, 5, 4, 3, 2, 7, 6, 5, 4, 3, 2, and si.emso rejects all eight TFN probes, so judging one says nothing about a TFN; the R365 family)', 'checking whether a 13-digit South African identity number string is well-formed (the South-African-ID-validation family — a South African ID has a date leg and a Luhn-algorithm check digit, and za.idnr rejects all eight TFN probes, so judging one says nothing about a TFN)', 'checking whether a 9-digit Israeli identity number string is well-formed (the Israeli-ID-validation family — an Israeli ID has a Luhn-algorithm check digit, and judging one says nothing about a TFN)', 'checking whether a 14-digit Egyptian national identity number string is well-formed (the Egyptian-national-ID-validation family — an Egyptian national ID has a date leg and a mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether a Moroccan identity card number string is well-formed (the CIN-validation family — a CIN is format-only with no check digit, and judging one says nothing about a TFN)', 'checking whether an 11-digit Nigerian national identity number string is well-formed (the NIN-validation family — a NIN has a mod-11 check digit, and judging one says nothing about a TFN)', 'checking whether an 8-digit Kenyan identity number string is well-formed (the Kenyan-ID-validation family — a Kenyan ID is format-only with no check digit, and judging one says nothing about a TFN)', 'checking whether a string passes the Luhn check on its own (the luhn family — Luhn is a check-digit algorithm, not an identifier judgement, and it accepts the valid and all-zero TFN probes, so a bare algorithm pass says nothing about a TFN; the R350 family)', 'checking whether a string passes the Verhoeff check on its own (the verhoeff family — Verhoeff is a check-digit algorithm, not an identifier judgement, and it accepts none of the eight TFN probes, so a bare algorithm pass says nothing about a TFN; the R351 family)', 'checking whether a string passes the Damm check on its own (the damm family — Damm is a check-digit algorithm, not an identifier judgement, and it accepts the all-zero and all-9s TFN probes, so a bare algorithm pass says nothing about a TFN; the R352 family)', 'checking whether a string passes the ISO 7064 MOD 11,2 check as used inside an ISBN-10 (the isbn10-validation family — an ISBN-10 is a 10-digit book number with a mod-11 check character that can be X, the same length but a different rule from a bare MOD 11,2 judgement, and judging one says nothing about a TFN)', 'checking whether a string passes the ISO 7064 MOD 97,10 check as used inside an IBAN (the iban-mod-97-validation family — an IBAN rearranges the string and adds a country code and a length leg in front of the mod-97 check, so judging one says nothing about a bare TFN)', "checking whether a string passes the ISO 7064 MOD 11,10 check as used inside a German USt-IdNr (the ust-idnr-validation family — a USt-IdNr adds a 'DE' prefix and a different length in front of the MOD 11,10 check, so judging one says nothing about a bare TFN)", "checking whether a string passes the ISO 7064 MOD 11,10 check on its own (the iso7064-mod-11-10 family — MOD 11,10 gives '8' where the TFN digit gives '2' on the base '12345678', and it accepts only the '87654321' probe, so a bare algorithm pass says nothing about a TFN; the R353 family)", "looking up a cardholder's record by their card number over the network (the cardholder-record-lookup family — a registry query says the number belongs to that cardholder, not whether the string itself passes an ISO 7064 check, and it needs the network)", 'reading a TFN out of text or a document (the extraction family)', 'generating a TFN number (the generation family)', 'checking whether a 9-digit Canadian business number string is well-formed (the BN-validation family — a BN is a 9-digit Canadian business number with a Luhn check digit, and it accepts the valid and spaced TFN probes, so judging one says nothing about a TFN)', 'checking whether a 10-digit British Columbia personal health number string is well-formed (the BC-PHN-validation family — a BC PHN has a mod-11 check digit, and stdnum ships no ca.bcphn module at all, so judging one says nothing about a TFN)', 'checking whether an Australian VAT number string is well-formed (the VAT-validation family — stdnum.au.vat IS stdnum.au.abn under an alias, so a vat-spelled call judges an 11-digit ABN, not a TFN, and judging one says nothing about a TFN)', 'checking whether a string is a well-formed Thai postcode (the Thai-postcode family — a Thai postcode has five digits with no check digit, and judging one says nothing about a TFN)', 'looking up whether a TFN belongs to a person (the population-registry-lookup family — a registry query says the number belongs to that person, not whether the string itself passes a TFN shape, and it needs the network)', 'issuing a TFN to a person (the TFN-issuance family — issuance is a registry act, not a string judgement, and judging a string says nothing about whether a number was issued)', 'importing a bare tfn or au package from PyPI (the bare-package family — no bare tfn package exists on PyPI at all, and the bare au package is an async framework with no validate route, so an import tfn or import au call is NOT TFN evidence — the opposite of the EGN family, where the bare package IS a real judge)', "checking whether a 10-digit UK taxpayer reference string is well-formed (the UTR-validation family — a UTR is a 10-digit number with a single mod-11 check digit at the front, and gb.utr accepts only the long TFN probe '1234567820', so judging one says nothing about a TFN; the R359 family)", 'using a package whose name merely contains tfn (the tfn-substring family — the letters tfn sit inside no ordinary English word, but the letters au sit inside audio and author and because with no word boundary before them, and no package name containing tfn judges a TFN)', 'checking whether a 22-digit Argentine bank account number string is well-formed (the CBU-validation family — a CBU is a 22-digit number with two mod-10 check digits, and it rejects all eight TFN probes, so judging one says nothing about a TFN; the R357 family)')
HAZARD_SENTENCES = ('In tool docs it almost always names judging whether a string passes a TFN shape, but it can also name checking a person record in a registry, not a number judgement, so a doc that means that is a false positive the tool flags for a human.', 'In tool docs it almost always names judging whether a string passes a TFN shape, but it can also name a validation feature listed in a roadmap, not one the tool implements, so a doc that means that is a false positive the tool flags for a human.', "It almost always names software which judges whether strings pass a TFN shape, but it can also name a hosted web page that checks a pasted value, not the tool's own code, so a doc that means that is a false positive the tool flags for a human.", 'It almost always names judging whether a string passes a TFN shape, but it can also name a check on a person record, not a number judgement, so a doc that means that is a false positive the tool flags for a human.', 'It almost always names judging whether a string passes a TFN shape, but it can also name a manual step in a runbook, not code, so a doc that means that is a false positive the tool flags for a human.', 'It almost always names judging whether a string passes a TFN shape, but it can also name confirming that a displayed number belongs to the right person, a visual step rather than a judgement about the string, so a doc that means that is a false positive the tool flags for a human.', "It almost always names judging whether a string passes a TFN shape, but it can also name a sentence produced by a platform that runs the check — an external service showing a pass result at ingest time — not by the module's own code, so a doc that means that is a false positive the tool flags for a human.", 'It almost always names judging whether a string passes a TFN shape, but it can also name a manual step in a runbook, not code, so a doc that means that is a false positive the tool flags for a human.', 'It almost always names judging whether a string passes a TFN shape, but it can also name a spec section with no validation code behind it, so a doc that means that is a false positive the tool flags for a human.', 'It almost always names a string that passed a validity judgement, but it can also name example output text in docs, with no validation call behind it, so a doc that means that is a false positive the tool flags for a human.', 'It almost always names the outcome of a validity judgement, but it can also name example output text in docs, with no validation call behind it, so a doc that means that is a false positive the tool flags for a human.', 'It almost always names the outcome of a validity judgement, but it can also name example error text in docs, with no validation call behind it, so a doc that means that is a false positive the tool flags for a human.', 'It almost always names whether a string passes a TFN shape, but it can also name a config flag or a column name, with no validation call behind it, so a doc that means that is a false positive the tool flags for a human.', "It almost always names software which judges whether strings pass a TFN shape, but it can also name a hosted web page that checks a pasted value, not the tool's own code, so a doc that means that is a false positive the tool flags for a human.", 'It almost always names judging whether a string passes a TFN shape, but it can also name a manual step in a runbook, not code, so a doc that means that is a false positive the tool flags for a human.', 'It almost always names judging whether a string passes a TFN shape, but it can also name a validation feature listed in a roadmap, not one the tool implements, so a doc that means that is a false positive the tool flags for a human.', "It almost always names software which judges whether strings pass a TFN shape, but it can also name a hosted web page that checks a pasted value, not the tool's own code, so a doc that means that is a false positive the tool flags for a human.", 'It almost always names judging whether a string passes an Australian number shape, but it can also name a manual step in a runbook, not code, so a doc that means that is a false positive the tool flags for a human.', 'It almost always names judging whether a string passes an Australian number shape, but it can also name a spec section with no validation code behind it, so a doc that means that is a false positive the tool flags for a human.', 'It almost always names judging whether a string passes a TFN shape, but it can also name a validation feature listed in a roadmap, not one the tool implements, so a doc that means that is a false positive the tool flags for a human.', 'The bare term "tfn" alone is NOT an TFNVALIDATION wording: it names the number itself and an Australian tax code entry, not a judgement about it — and the letters "tfn" sit inside no ordinary English word — so a doc that only ever says "tfn" with no validation verb is not a claim this tool flags.', 'The bare term "au" alone is NOT an TFNVALIDATION wording: it names the country code itself, not a judgement about it — and the letters "au" also appear inside "audio" and "author" and "because" — so a doc that only ever says "au" with no validation verb is not a claim this tool flags.', 'The bare term "australian taxation office number" alone is NOT an TFNVALIDATION wording: it names the number itself, not a judgement about it, so a doc that only ever says "australian taxation office number" with no validation verb is not a claim this tool flags.', 'The bare term "TFN number" alone is NOT an TFNVALIDATION wording: it names the number itself, not a judgement about it, so a doc that only ever says "TFN number" with no validation verb is not a claim this tool flags.', 'The bare term "taxation office number" alone is NOT an TFNVALIDATION wording: it names the number itself, not a judgement about it, so a doc that only ever says "taxation office number" with no validation verb is not a claim this tool flags.', 'The bare term "check digit" alone is NOT an TFNVALIDATION wording: it names the digit itself, not a judgement about it, so a doc that only ever says "check digit" with no validation verb is not a claim this tool flags.', 'The bare term "weights" alone is NOT an TFNVALIDATION wording: it names the weight set inside a TFN number, not a judgement about a number, so a doc that only ever says "weights" with no validation verb is not a claim this tool flags.', 'The bare term "mod 11" alone is NOT an TFNVALIDATION wording: it names a check-digit arithmetic, not a judgement about a TFN number, so a doc that only ever says "mod 11" with no TFN verb is not a claim this tool flags.', 'The bare term "tax file number" alone is NOT an TFNVALIDATION wording: it names the number itself, not a judgement about it, so a doc that only ever says "tax file number" with no validation verb is not a claim this tool flags.', 'The module judges the check digit only, so a pass never proves the person exists.', 'There is no registry lookup in this family, so the module never asks any population registry whether a person exists.', 'The format leg fires first, so an empty input fails on format before any other leg is reached.', 'The number is eight or nine digits, so an eight- or nine-digit string is judged as a tax number.', 'The all-zero string passes, so a pass never proves the digits are plausible.', 'The empty string fails on format, so an empty input is never a pass.', 'Spaces are stripped anywhere, so 123 456 782 passes even when written with separators.', 'Hyphens and dots and colons and underscores are kept, so a hyphenated or dotted input fails even when the digits are right.', 'An em-dash or en-dash maps to a hyphen and is kept, so a dashed input fails even when the digits are right.', 'No prefix is stripped, so an AU-prefixed input fails even when the digits are right.', 'Fullwidth digits map to ASCII before any leg fires while Arabic-Indic digits fail the format leg, so the fullwidth form of a passing number is a pass and the Arabic-Indic form is not.', 'A zero-width space is not mapped and fails, while a non-breaking space at either end maps to a space and is stripped, so a passing number followed by a zero-width space fails and a passing number followed by a non-breaking space still passes.', 'A tab or newline at either end is stripped, so a passing number followed by a tab is still a pass, while a tab inside the digits is not stripped and fails.', 'The check digit is a weighted mod-11 sum, so the same digit weighs differently by position.', 'The ninth digit contributes ten times its value, so some eight-digit bases have no completing digit at all.', 'The check digit sits at the end, so changing the last digit breaks the check while the other characters stay the same.', 'A leading-zero number passes, so a pass never proves the first digit is nonzero.', 'There is no component leg, so the module never raises InvalidComponent at all.', 'A single-element list and a list of pieces and a tuple or a set holding a passing number all pass, so any of those containers is judged like a one-item list.', 'An empty list fails on format, so an empty container is never a pass.', 'An int or bytes or None input fails on format, so the integer 123456782 and its bytes form and None are never a pass.', 'Format regroups into space-separated groups and never judges, so a bare format call only regroups and is never TFN evidence.', 'Compact only normalises, so a bare compact call is never TFN evidence.', 'Clean only removes characters, so a bare clean call is never TFN evidence.', 'Isdigits only checks digits, so a bare isdigits call is never TFN evidence.', 'The checksum function is a computation, so a bare checksum call is never TFN evidence, and it returns 0 on empty input instead of raising.', 'There is no calc_check_digit and no calc_check_digits and no info function on this module, so none of those names is a route here at all.', 'The module ships no get function at all, so there is no date-reading or gender-reading or region-reading call here.', 'There is no get_bank and no get_branch and no get_account on this module, so the library never extracts anything from a TFN number.', 'There is no online-lookup function on this module, so the module never queries any registry or tax service.', 'There is no to_iban function on this module, so no conversion call is a thing here at all.', 'Validators ships no TFN predicate, so there is no validators route in this family at all.', 'Validators card_number returns True on the valid probe and on the all-zero probe, so card_number is never TFN evidence.', 'Validators isin returns an error on every probe, so an isin call is never TFN evidence.', 'Idutils ships no TFN scheme, so there is no idutils route in this family at all, while its is_pmid matches seven of the eight probes.', 'Idutils is_viaf matches five of the eight probes and is_gnd matches three of them, so either match says nothing about a TFN number.', 'The passing string passes twenty modules at once, so a pass under another module never proves a TFN pass.', 'The second passing string passes eight modules at once, so its eight-digit form has seven false friends.', 'The all-zero string passes twenty modules at once, so the audit records which module a call judges.', 'The module was enumerated from stdnum 2.2, so a later stdnum release may add modules and this spec pins exactly this one.', 'The audit does not cross-match a country-specific wording to its module, so a doc claiming the Australian wording and code calling only another module still counts as a match.', 'A doc that lists the generic wording in a roadmap names a feature, not code, so it is a false positive the module flags for a human.', "A doc that names a hosted web page checker names a web page, not the module's own code, so it is a false positive the module flags for a human.", 'A doc that names a manual runbook step names a human step, not code, so it is a false positive the module flags for a human.', 'A dict input fails on format, so a dict holding a passing number is never a pass.', 'A two-element list fails on length, so a list holding two copies of a passing number is never a pass.', 'Australia has no IBAN, so a TFN pass never implies an IBAN pass and there is no Australian IBAN to pass.', 'The bare tfn package does not exist on PyPI and the bare au package is an async framework with no validate route, so neither import is TFN evidence, the opposite of the EGN family where the bare package judges.', 'The checksum function does not compact its input, so a bare checksum call raises TypeError on None and on an int instead of a format error.', 'The checksum function stops when its weights run out, so a longer input feeds only nine digits into the sum instead of all of them.', 'The checksum function on bytes reads byte values instead of digits, so a bytes input gives a wrong sum instead of raising.', 'A letter inside the digits raises ValueError in the checksum function, so a bare checksum call is not a judgement at all.', 'The au vat name judges ABNs, so a vat-spelled call is never TFN evidence.', 'The letters au also appear inside audio and author and because, and the letters tfn sit inside no ordinary English word, so a doc about audio or about an author never fires a claim, because the matcher needs word boundaries.')
VALIDATORS_ABSENT = ('tfn', 'is_tfn', 'au_tfn', 'is_au_tfn', 'tax_file_number', 'is_tax_file_number', 'au', 'is_au', 'australian_tfn', 'is_australian_tfn', 'australian_tax_file_number', 'ato', 'is_ato', 'tax_file', 'is_tax_file', 'australia', 'is_australia')
ABSENT_MODULES = ('stdnum.au.vat', 'stdnum.au.tin', 'stdnum.au.gst', 'stdnum.au.iban', 'stdnum.au.nzbn', 'stdnum.au.bank', 'stdnum.ar.personalid', 'stdnum.ar.vat', 'stdnum.ro.vat', 'stdnum.ca.bcphn')
EVIDENCE_NEGATIVE = [
'from stdnum.au.tfn import compact\ncompact(x)',
'from stdnum.au.tfn import clean\nclean(x)',
'from stdnum.au.tfn import isdigits\nisdigits(x)',
'from stdnum.au.tfn import checksum\nchecksum(x)',
'from stdnum.au.tfn import format\nformat(x)',
'from stdnum.au import tfn\ntfn.compact(x)',
'from stdnum.au import tfn\ntfn.checksum(x)',
'from stdnum.au import tfn\ntfn.format(x)',
'from stdnum.au.acn import to_abn\nto_abn(x)',
'from stdnum.au.tfn import validate\n',
'from stdnum.au.tfn import validate\nfrom stdnum.au.tfn import is_valid\n',
'from stdnum import luhn\nluhn.is_valid(x)',
'from stdnum import verhoeff\nverhoeff.is_valid(x)',
'from stdnum import damm\ndamm.is_valid(x)',
'from stdnum import gs1_128\ngs1_128.validate(x)',
'from stdnum.iso7064 import mod_11_10\nmod_11_10.is_valid(x)',
'from stdnum.iso7064 import mod_11_10\nmod_11_10.calc_check_digit(x)',
'from stdnum.iso7064 import mod_11_2\nmod_11_2.is_valid(x)',
'from stdnum.au import abn\nabn.is_valid(x)',
'from stdnum.au import acn\nacn.is_valid(x)',
'from stdnum.nz import ird\nird.is_valid(x)',
'from stdnum.pl import pesel\npesel.is_valid(x)',
'from stdnum.fr import siren\nsiren.is_valid(x)',
'from stdnum.nl import bsn\nbsn.is_valid(x)',
'from stdnum.es import dni\ndni.is_valid(x)',
'from stdnum import isni\nisni.is_valid(x)',
'from stdnum.cn import ric\nric.is_valid(x)',
'from stdnum import isin\nisin.is_valid(x)',
'import stdnum.luhn\nstdnum.luhn.is_valid(x)',
'import stdnum.verhoeff\nstdnum.verhoeff.is_valid(x)',
'import stdnum.damm\nstdnum.damm.is_valid(x)',
'import stdnum.gs1_128\nstdnum.gs1_128.is_valid(x)',
'import stdnum.iso7064.mod_11_10\nstdnum.iso7064.mod_11_10.is_valid(x)',
'import stdnum.li.peid\nstdnum.li.peid.is_valid(x)',
'import stdnum.au.abn\nstdnum.au.abn.is_valid(x)',
'import stdnum.au.acn\nstdnum.au.acn.is_valid(x)',
'import stdnum.au.vat\nstdnum.au.vat.is_valid(x)',
'import stdnum.nz.ird\nstdnum.nz.ird.is_valid(x)',
'import stdnum.us.ssn\nstdnum.us.ssn.is_valid(x)',
'import stdnum.ca.sin\nstdnum.ca.sin.is_valid(x)',
'import stdnum.fi.veronumero\nstdnum.fi.veronumero.is_valid(x)',
'import stdnum.cr.cr\nstdnum.cr.cr.is_valid(x)',
'import stdnum.jp.in_\nstdnum.jp.in_.is_valid(x)',
'import stdnum.de.stnr\nstdnum.de.stnr.is_valid(x)',
'import stdnum.kr.brn\nstdnum.kr.brn.is_valid(x)',
'import stdnum.gb.nhs\nstdnum.gb.nhs.is_valid(x)',
'import stdnum.gb.vat\nstdnum.gb.vat.is_valid(x)',
'import stdnum.gb.utr\nstdnum.gb.utr.is_valid(x)',
'import stdnum.sg.uen\nstdnum.sg.uen.is_valid(x)',
'import stdnum.us.rtn\nstdnum.us.rtn.is_valid(x)',
'import stdnum.ch.esr\nstdnum.ch.esr.is_valid(x)',
'import stdnum.pt.cc\nstdnum.pt.cc.is_valid(x)',
'import stdnum.ec.ruc\nstdnum.ec.ruc.is_valid(x)',
'import stdnum.si.ddv\nstdnum.si.ddv.is_valid(x)',
'import stdnum.si.maticna\nstdnum.si.maticna.is_valid(x)',
'import stdnum.ro.cf\nstdnum.ro.cf.is_valid(x)',
'import stdnum.ro.cui\nstdnum.ro.cui.is_valid(x)',
'import stdnum.th.pin\nstdnum.th.pin.is_valid(x)',
'import stdnum.th.tin\nstdnum.th.tin.is_valid(x)',
'import stdnum.th.moa\nstdnum.th.moa.is_valid(x)',
'import stdnum.co.nit\nstdnum.co.nit.is_valid(x)',
'import stdnum.pk.cnic\nstdnum.pk.cnic.is_valid(x)',
'import stdnum.ru.ogrn\nstdnum.ru.ogrn.is_valid(x)',
'import stdnum.jp.cn\nstdnum.jp.cn.is_valid(x)',
'import stdnum.mk.edb\nstdnum.mk.edb.is_valid(x)',
'import stdnum.fr.nif\nstdnum.fr.nif.is_valid(x)',
'import stdnum.md.idno\nstdnum.md.idno.is_valid(x)',
'import stdnum.ean\nstdnum.ean.is_valid(x)',
'import stdnum.imei\nstdnum.imei.is_valid(x)',
'import stdnum.imsi\nstdnum.imsi.is_valid(x)',
'import stdnum.meid\nstdnum.meid.is_valid(x)',
'import stdnum.ar.cbu\nstdnum.ar.cbu.is_valid(x)',
'import stdnum.ar.cuit\nstdnum.ar.cuit.is_valid(x)',
'import stdnum.ar.dni\nstdnum.ar.dni.is_valid(x)',
'import stdnum.us.ein\nstdnum.us.ein.is_valid(x)',
'import stdnum.us.tin\nstdnum.us.tin.is_valid(x)',
'import stdnum.us.atin\nstdnum.us.atin.is_valid(x)',
'import stdnum.fr.nir\nstdnum.fr.nir.is_valid(x)',
'import stdnum.fr.siren\nstdnum.fr.siren.is_valid(x)',
'import stdnum.fr.siret\nstdnum.fr.siret.is_valid(x)',
'import stdnum.be.nn\nstdnum.be.nn.is_valid(x)',
'import stdnum.es.ccc\nstdnum.es.ccc.is_valid(x)',
'import stdnum.fi.hetu\nstdnum.fi.hetu.is_valid(x)',
'import stdnum.de.idnr\nstdnum.de.idnr.is_valid(x)',
'import stdnum.hr.oib\nstdnum.hr.oib.is_valid(x)',
'import stdnum.dk.cvr\nstdnum.dk.cvr.is_valid(x)',
'import stdnum.ua.edrpou\nstdnum.ua.edrpou.is_valid(x)',
'import stdnum.gt.nit\nstdnum.gt.nit.is_valid(x)',
'import stdnum.lt.asmens\nstdnum.lt.asmens.is_valid(x)',
'import stdnum.ru.inn\nstdnum.ru.inn.is_valid(x)',
'import stdnum.nz.bankaccount\nstdnum.nz.bankaccount.is_valid(x)',
'import validators\nvalidators.visa(x)',
'import validators\nvalidators.mastercard(x)',
'import validators\nvalidators.amex(x)',
'import validators\nvalidators.discover(x)',
'import validators\nvalidators.diners(x)',
'import validators\nvalidators.jcb(x)',
'import validators\nvalidators.unionpay(x)',
'import validators\nvalidators.isin(x)',
'import validators\nvalidators.card_number(x)',
'import validators\nvalidators.card(x)',
'import validators\nvalidators.iban(x)',
'import validators\nvalidators.email(x)',
'import validators\nvalidators.url(x)',
'import idutils\nidutils.is_handle(x)',
'import idutils\nidutils.is_rfc3987_iri(x)',
'import idutils\nidutils.is_email(x)',
'import idutils\nidutils.is_url(x)',
'import idutils\nidutils.is_urn(x)',
'import idutils\nidutils.is_lsid(x)',
'import idutils\nidutils.is_isbn(x)',
'import idutils\nidutils.is_pmid(x)',
'import idutils\nidutils.is_viaf(x)',
'import idutils\nidutils.is_gnd(x)',
'import idutils\nidutils.is_ean8(x)',
'import idutils\nidutils.is_issn(x)',
'import idutils\nidutils.is_orcid(x)',
'import idutils\nidutils.is_doi(x)',
'import idutils\nidutils.normalize_pid(x, scheme="tfn")',
'import idutils\nidutils.to_url(x, scheme="tfn")',
'import idutils\nidutils.detect_identifier_schemes(x)',
'import tfn\ntfn.validate(x)',
'import tfn\ntfn.is_valid(x)',
'import au\nau.validate(x)',
'import au\nau.is_valid(x)',
'import re\nre.match("079X", x)',
'import re\nre.match(r"[0-9]{8,9}", x)',
'"validate tfn"',
"'tfn validation'",
'# validate tfn\nx = 1',
'validate',
'import subprocess\nsubprocess.run(["check", x])',
'def broken(:\n',
]

class AuditTests(unittest.TestCase):
    def test_lists(self):
        self.assertEqual((TFNVALIDATION, NOTFNVALIDATION, GENERIC_NAMES), EXPECTED)
        self.assertEqual(tuple(map(len, map(set, EXPECTED))), (50, 24, 24))
        self.assertEqual(README_PROSE_BAN, TFNVALIDATION + NOTFNVALIDATION)
        self.assertEqual(len(README_PROSE_BAN), 74)
        for no in NOTFNVALIDATION:
            with self.subTest(no=no): self.assertTrue(any(yes in no for yes in TFNVALIDATION))
        for name in GENERIC_NAMES:
            with self.subTest(name=name): self.assertIn(name.replace('_', ' '), TFNVALIDATION)
        for a,b in ((TFNVALIDATION, NOTFNVALIDATION), (TFNVALIDATION, GENERIC_NAMES), (NOTFNVALIDATION, GENERIC_NAMES)):
            self.assertFalse(set(a) & set(b))

    def test_claims(self):
        for words, expected in ((TFNVALIDATION,(True,False)), (NOTFNVALIDATION,(False,True))):
            for word in words:
                with self.subTest(word=word): self.assertEqual(claims(word), expected)
        self.assertEqual(claims('does not validate tfn'), (False, True))
        for word in ('validates tfns', 'audio', 'author', 'because', 'tfn', 'au'):
            with self.subTest(word=word): self.assertEqual(claims(word), (False,False))
        self.assertEqual(claims(prose('```\ntfn validation\n```')), (False,False))
        self.assertEqual(claims(prose('~~~\ntfn validation\n~~~')), (False,False))
        self.assertEqual(claims('`tfn validation`'), (True,False))
        for word, value in [('documented tfn validation claim false',(True,False)), ('tfn validation claim audit',(True,False)), ('documented no tfn validation claim false',(False,True))]:
            with self.subTest(word=word): self.assertEqual(claims(word),value)

    def test_stdnum(self):
        try:
            import stdnum
            from stdnum.au import tfn
            from stdnum.exceptions import InvalidFormat, InvalidLength, InvalidChecksum
        except ImportError: self.skipTest('python-stdnum is not installed')
        self.assertEqual(importlib.metadata.version('python-stdnum'), '2.2')
        self.assertEqual(importlib.metadata.version('validators'), '0.36.0')
        self.assertEqual(importlib.metadata.version('idutils'), '1.7.2')
        source = open(inspect.getsourcefile(tfn)).read()
        self.assertEqual(len(source.splitlines()), 87)
        self.assertIn('(1, 4, 3, 7, 5, 8, 6, 9, 10)', source)
        self.assertEqual(' '.join(tfn.validate.__doc__.split()), 'Check if the number is a valid TFN. This checks the length, formatting and check digit.')
        self.assertEqual(' '.join(tfn.is_valid.__doc__.split()), 'Check if the number is a valid TFN.')
        self.assertEqual(' '.join(tfn.checksum.__doc__.split()), 'Calculate the checksum.')
        valid = ('123456782','87654321','876543210','10000006','100000001','00012345','00000000','000000000','123 456 782','12 3456 782','87 654 321',' 123456782 ','123456782\t','123456782\n','123456782\r\n','123456782\u00a0','123456782\u2003','１２３４５６７８２','８７６５４３２１')
        for value in valid:
            with self.subTest(valid=value): self.assertTrue(tfn.is_valid(value))
        returns = {'123456782':'123456782','87654321':'87654321','876543210':'876543210','10000006':'10000006','100000001':'100000001','00012345':'00012345','00000000':'00000000','000000000':'000000000','123 456 782':'123456782','12 3456 782':'123456782','87 654 321':'87654321',' 123456782 ':'123456782','123456782\t':'123456782','123456782\n':'123456782','123456782\r\n':'123456782','123456782\u00a0':'123456782','123456782\u2003':'123456782','１２３４５６７８２':'123456782','８７６５４３２１':'87654321'}
        for value, result in returns.items():
            with self.subTest(validate=value): self.assertEqual(tfn.validate(value), result)
        for value in (['123456782'],['12345678','2'],('123456782',),{'123456782'},iter(['123456782'])):
            with self.subTest(container=str(value)): self.assertEqual(tfn.validate(value),'123456782')
        badcheck=('12345678','123456789','999999999','99999999','11111111','111111111','01234567','12345670','123 456 78','999 999 999')
        badformat=('','12345A78','1234567A','123456789A','123-456-782','123.456.782','123_456_782','123\t456\t782','123\n456\n782','AU123456782','au123456782','123456782x','12345678A','123456782.','123456782-','123456782\u2014','123456782\u2013','123456782\u200b','12345678\u200b2','123:456:782','12345678:',123456782,b'123456782',None,[None],[123],{1:'123456782'},{'x':'123456782'},[], '١٢٣٤٥٦٧٨٢')
        badlength=('0','1234567','1234567890','12345678901','12 34',['123456782','123456782'])
        for values, exc in ((badcheck,InvalidChecksum),(badformat,InvalidFormat),(badlength,InvalidLength)):
            for value in values:
                with self.subTest(invalid=str(value)):
                    self.assertFalse(tfn.is_valid(value))
                    with self.assertRaises(exc) as ctx: tfn.validate(value)
                    self.assertIs(type(ctx.exception),exc)
        checks={'123456782':0,'12345678':2,'123456789':4,'999999999':4,'99999999':2,'00000000':0,'000000000':0,'11111111':10,'111111111':9,'10000000':1,'100000000':1,'01234567':3,'1234567':7,'12345670':7,'87654321':0,'876543210':0,'1234567890':4,'12345678901':4,'':0}
        for value, result in checks.items():
            with self.subTest(checksum=value): self.assertEqual(tfn.checksum(value),result)
        for value, result in [(b'12345678',9),(['12345678'],4)]: self.assertEqual(tfn.checksum(value),result)
        for value, exc in [('1234567A',ValueError),(None,TypeError),(12345678,TypeError)]:
            with self.subTest(checksum=str(value)):
                with self.assertRaises(exc) as ctx: tfn.checksum(value)
                self.assertIs(type(ctx.exception),exc)
        for value, result in [('123456782','123 456 782'),('87654321','876 543 21'),('876543210','876 543 210'),('123456789','123 456 789'),('123','123  '),('','  '),('12345678A','123 456 78A'),('123-456-782','123 -45 6-782')]:
            with self.subTest(format=value): self.assertEqual(tfn.format(value),result)
        compact_cases = [('123 456 782','123456782'),(' 123456782 ','123456782'),('123456782\t','123456782'),('123-456-782','123-456-782'),('123.456.782','123.456.782'),('123:456:782','123:456:782'),('123_456_782','123_456_782'),('123456782\u2014','123456782-'),('123456782\u2013','123456782-'),('123456782\u00a0','123456782'),('123456782\u2003','123456782'),('123456782\u200b','123456782\u200b'),('123\t456\t782','123\t456\t782'),('AU123456782','AU123456782'),('au123456782','au123456782'),('AU 123456782','AU123456782'),('123456782-','123456782-'),('１２３４５６７８２','123456782'),('١٢٣٤٥٦٧٨٢','١٢٣٤٥٦٧٨٢'),(['123456782'],'123456782'),({'x':'123456782'},'x'),([], '')]
        for value, result in compact_cases:
            with self.subTest(compact=str(value)): self.assertEqual(tfn.compact(value),result)
        self.assertEqual(tfn.clean(' 123456782 '),' 123456782 ')
        self.assertEqual(tfn.clean('123-456-782'),'123-456-782')
        for name in ('calc_check_digit','calc_check_digits','info','get_bank','get_branch','get_account','get_account_number','mask','split','get_iban','to_iban','check_kps','get_gender','get_region','generate','get_county','get_birth_date'):
            with self.subTest(absent=name): self.assertFalse(hasattr(tfn,name))
        for name in ('checksum','format','validate','is_valid','compact','clean','isdigits'):
            with self.subTest(present=name): self.assertTrue(hasattr(tfn,name))
        for probe, expected in zip(PROBES, SETS):
            actual=set()
            for info in pkgutil.walk_packages(stdnum.__path__, 'stdnum.'):
                try:
                    mod=importlib.import_module(info.name)
                    if hasattr(mod,'is_valid') and mod.is_valid(probe): actual.add(info.name[7:])
                except Exception: pass
            with self.subTest(sweep=probe): self.assertEqual(actual,set(expected.split()))
        for flags, failures in ((0,1),(doctest.ELLIPSIS,1),(doctest.IGNORE_EXCEPTION_DETAIL,0),(doctest.IGNORE_EXCEPTION_DETAIL | doctest.ELLIPSIS,0)):
            import io, contextlib
            with contextlib.redirect_stdout(io.StringIO()): result=doctest.testmod(tfn, optionflags=flags)
            with self.subTest(flags=flags): self.assertEqual((result.failed,result.attempted),(failures,3))

    def test_routes(self):
        for source in ('from stdnum.au.tfn import validate\nvalidate(x)', 'from stdnum.au.tfn import is_valid as v\nv(x)', 'import stdnum.au.tfn as x\nx.validate(y)', 'from stdnum.au import tfn\ntfn.is_valid(y)', 'import stdnum.au\nstdnum.au.tfn.validate(y)', 'import stdnum\nstdnum.au.tfn.validate(y)', 'from stdnum import au\nau.tfn.validate(y)', 'import stdnum.au as au\nau.tfn.is_valid(y)'):
            with self.subTest(source=source): self.assertTrue(evidence(source))
        for name in GENERIC_NAMES:
            with self.subTest(name=name): self.assertTrue(evidence('result.'+name+'(x)'))
        for source in ('validate(x)', 'x.validate(x)', 'import tfn\ntfn.validate(x)', 'import au\nau.validate(x)', 'import tfn\ntfn.is_valid(x)', 'import au\nau.is_valid(x)', 'from stdnum.au.tfn import validate\ndef validate(x): pass\nvalidate(x)', 'import stdnum.au.tfn as x\nx=object()\nx.validate(y)', 'from stdnum.au.tfn import validate\n', 'import stdnum.au\nau.tfn.validate(y)'):
            with self.subTest(source=source): self.assertFalse(evidence(source))
        hand = "import re\ndef check(value):\n    weights = (1,4,3,7,5,8,6,9,10)\n    return bool(re.fullmatch(r'[0-9]{8,9}', value)) and sum(int(n)*w for n,w in zip(value,weights)) % 11 == 0\n"
        self.assertTrue(evidence(hand))
        self.assertFalse(evidence(hand.replace('{8,9}', '{9}')))
        self.assertFalse(evidence(hand.replace('6,9,10', '6,9,1')))
        self.assertFalse(evidence(hand.replace('% 11 == 0', '% 11')))
        lenform = "def check(value):\n    weights = (1,4,3,7,5,8,6,9,10)\n    if len(value) not in (8, 9):\n        return False\n    return checksum(value) != 0\ndef checksum(value):\n    return sum(w * int(n) for w, n in zip(weights, value)) % 11\n"
        self.assertTrue(evidence(lenform))
        loopform = "def check(value):\n    weights = (1,4,3,7,5,8,6,9,10)\n    total = 0\n    for w, n in zip(weights, value):\n        total += w * int(n)\n    return len(value) in (8, 9) and total % 11 == 0\n"
        self.assertTrue(evidence(loopform))
        self.assertFalse(evidence('weights = (1,4,3,7,5,8,6,9,10)\n'))
        self.assertFalse(evidence("import re\nx = re.fullmatch(r'[0-9]{8,9}', v)\n"))
        try:
            import stdnum
            from stdnum.au import tfn
        except ImportError: self.skipTest('python-stdnum is not installed')
        self.assertEqual(tfn.validate('123 456 782'),'123456782')
        self.assertTrue(evidence(open(inspect.getsourcefile(tfn)).read()))
        for mod in ('stdnum.nz.ird', 'stdnum.luhn', 'stdnum.damm', 'stdnum.verhoeff', 'stdnum.us.ssn', 'stdnum.li.peid', 'stdnum.au.abn', 'stdnum.au.acn', 'stdnum.iso7064.mod_11_10'):
            with self.subTest(false_friend=mod):
                module = importlib.import_module(mod)
                self.assertFalse(evidence(open(inspect.getsourcefile(module)).read()))

    def test_not_evidence(self):
        for source in EVIDENCE_NEGATIVE:
            with self.subTest(source=source): self.assertFalse(evidence(source))
        for name in ('compact','clean','isdigits','checksum','format'):
            with self.subTest(name=name): self.assertFalse(evidence('from stdnum.au.tfn import '+name+'\n'+name+'(x)'))
        try:
            import stdnum
            from stdnum import luhn, verhoeff, damm
            from stdnum.au import tfn, abn, acn
            import stdnum.au as au_pkg
            import validators, idutils
            from validators.utils import ValidationError
            from stdnum.iso7064 import mod_11_10, mod_11_2, mod_37_36, mod_37_2, mod_97_10
            from stdnum import iban as stdnum_iban
            from stdnum.es import iban as es_iban
            from stdnum.ar import cbu
            from stdnum.nz import bankaccount
            from stdnum.cn import ric
            from stdnum.exceptions import InvalidChecksum, InvalidFormat
        except ImportError: self.skipTest('upstream libraries are not installed')
        for probe in PROBES:
            with self.subTest(probe=probe):
                self.assertEqual(luhn.is_valid(probe),probe in (PROBES[0],PROBES[2]))
                self.assertFalse(verhoeff.is_valid(probe))
                self.assertEqual(damm.is_valid(probe),probe in (PROBES[2],PROBES[3]))
                self.assertIsInstance(validators.isin(probe),ValidationError)
                if probe in (PROBES[0], PROBES[2]): self.assertIs(validators.card_number(probe),True)
                else: self.assertIsInstance(validators.card_number(probe),ValidationError)
        for name, module in SIBLINGS.items():
            with self.subTest(sibling=name):
                mod = importlib.import_module('stdnum.' + name)
                self.assertEqual(tuple(i for i, p in enumerate(PROBES) if mod.is_valid(p)), module)
        self.assertEqual(mod_11_10.calc_check_digit('12345678'),'8')
        self.assertEqual(mod_11_10.calc_check_digit('10000000'),'8')
        self.assertEqual(acn.to_abn('123456782'),'62123456782')
        self.assertTrue(abn.is_valid('51 824 753 556'))
        self.assertTrue(acn.is_valid('004 085 616'))
        self.assertTrue(hasattr(abn, 'calc_check_digits'))
        self.assertTrue(bankaccount.is_valid('01-0242-0100194-00'))
        self.assertTrue(cbu.is_valid('2850590940090418135201'))
        self.assertFalse(tfn.is_valid('2850590940090418135201'))
        self.assertFalse(tfn.is_valid('51 824 753 556'))
        self.assertFalse(tfn.is_valid('004 085 616'))
        self.assertFalse(tfn.is_valid('01-0242-0100194-00'))
        self.assertIs(au_pkg.vat, au_pkg.abn)
        self.assertIsNot(au_pkg.vat, tfn)
        self.assertFalse(hasattr(stdnum_iban, 'au'))
        for probe in PROBES:
            with self.subTest(australian_siblings=probe):
                self.assertFalse(abn.is_valid(probe))
                self.assertFalse(acn.is_valid(probe))
                self.assertFalse(es_iban.is_valid(probe))
                for fn in (validators.visa, validators.mastercard, validators.amex, validators.iban, validators.email, validators.url):
                    self.assertIsInstance(fn(probe), ValidationError)
                with self.assertRaises(InvalidChecksum) as ctx: stdnum_iban.validate(probe)
                self.assertIs(type(ctx.exception), InvalidChecksum)
        with self.assertRaises(InvalidFormat) as ctx: tfn.validate('AU1234567820')
        self.assertIs(type(ctx.exception), InvalidFormat)
        for i, probe in enumerate(PROBES):
            with self.subTest(identifier_schemes=probe):
                expected = [['gnd','pmid'],['pmid'],['issn','ean8'],['pmid'],['pmid'],['gnd','pmid'],['gnd','pmid'],[]][i]
                self.assertEqual(idutils.detect_identifier_schemes(probe), expected)
                for fn in (idutils.is_isbn,idutils.is_ean13,idutils.is_isbn10,idutils.is_isbn13,idutils.is_orcid): self.assertFalse(fn(probe))
                for fn in (idutils.is_ean8,idutils.is_issn): self.assertEqual(bool(fn(probe)),i == 2)
                self.assertIsNone(idutils.is_doi(probe))
        self.assertEqual(idutils.normalize_pid('123456782', scheme='tfn'), '123456782')
        self.assertEqual(idutils.to_url('123456782', scheme='tfn'), '')
        self.assertFalse('tfn' in idutils.IDUTILS_PID_SCHEMES)
        self.assertFalse('au' in idutils.IDUTILS_PID_SCHEMES)
        for module in ABSENT_MODULES:
            with self.subTest(absent_module=module):
                with self.assertRaises(ModuleNotFoundError): importlib.import_module(module)
        self.assertEqual(tfn.compact('123-456-782'),'123-456-782')
        self.assertEqual(tfn.format('123456789'),'123 456 789')
        with self.assertRaises(TypeError): validators.card('123456782')
        for name in VALIDATORS_ABSENT:
            with self.subTest(absent=name): self.assertFalse(hasattr(validators,name))
        for i, probe in enumerate(PROBES):
            with self.subTest(idutils=probe):
                self.assertEqual(bool(idutils.is_pmid(probe)),i != 7)
                self.assertEqual(bool(idutils.is_gnd(probe)),i in (0,5,6))
                self.assertEqual(bool(idutils.is_viaf(probe)),i in (0,1,3,4,6))
        fresh = subprocess.run([sys.executable, '-c', 'import stdnum; print(hasattr(stdnum, "au"))'], capture_output=True, text=True)
        self.assertEqual(fresh.stdout.strip(), 'False')
        fresh = subprocess.run([sys.executable, '-c', 'import stdnum.au; import stdnum.au as a; print(hasattr(a, "abn"), hasattr(a, "vat"), hasattr(a, "tfn"), hasattr(a, "acn"))'], capture_output=True, text=True)
        self.assertEqual(fresh.stdout.strip(), 'True True False False')

    def test_cli(self):
        def run(*args): return subprocess.run([sys.executable,'-m','au_tfn_validation_claim_audit',*args],cwd=str(ROOT),capture_output=True,text=True)
        self.assertEqual(run('--version').stdout.strip(),'0.1.0')
        for wording, expected in [('documented tfn validation claim false',[True,False]), ('tfn validation claim audit',[True,False]), ('documented no tfn validation claim false',[False,True])]:
            script = 'import json; from au_tfn_validation_claim_audit.audit import claims; print(json.dumps(claims(' + repr(wording) + ')))'
            result = subprocess.run([sys.executable, '-c', script], cwd=str(ROOT), capture_output=True, text=True)
            with self.subTest(cli_claim=wording):
                self.assertEqual(result.returncode,0)
                self.assertEqual(json.loads(result.stdout),expected)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); (root/'README.md').write_text('tfn validation')
            result=run('audit',tmp,'--json'); self.assertEqual(result.returncode,2)
            self.assertEqual(json.loads(result.stdout)['findings'][0]['id'],'documented-tfn-validation-claim-false')
            (root/'README.md').write_text('no tfn validation'); (root/'main.py').write_text('from stdnum.au.tfn import validate\nvalidate(x)')
            result=run('audit',tmp,'--json'); self.assertEqual(result.returncode,2)
            self.assertEqual(json.loads(result.stdout)['findings'][0]['id'],'documented-no-tfn-validation-claim-false')
            (root/'README.md').unlink(); (root/'docs').mkdir(); (root/'docs/a.md').write_text('tfn validation'); (root/'main.py').unlink()
            self.assertEqual(run('audit',tmp).returncode,2)
            self.assertEqual(run('audit',tmp,'--ignore','docs').returncode,0)
            (root/'docs/a.md').unlink(); (root/'README.md').write_text('tfn validation')
            (root/'tests').mkdir(); (root/'tests/test_x.py').write_text('from stdnum.au.tfn import validate\nvalidate(x)')
            self.assertEqual(run('audit',tmp).returncode,0)
            self.assertEqual(run('audit',tmp,'--fail-on','medium').returncode,2)
            self.assertEqual(json.loads(run('audit',tmp,'--json','--fail-on','medium').stdout)['findings'][0]['severity'],'MEDIUM')
        self.assertEqual(run('audit','/nonexistent/r367').returncode,1)
        self.assertEqual(run('audit',str(ROOT)).returncode,0)
        readme=(ROOT/'README.md').read_text()
        self.assertEqual(claims(prose(readme)),(False,False))
        self.assertNotIn('the phrase',readme.lower()); self.assertNotIn('a tool that',readme.lower())
        self.assertEqual(len(REQUIRED_SENTENCES), 54)
        self.assertEqual(len(NEIGHBOURS), 204)
        self.assertEqual(len(HAZARD_SENTENCES), 83)
        for sentence in REQUIRED_SENTENCES:
            with self.subTest(required=sentence[:40]): self.assertIn(sentence, readme)
        for line in NEIGHBOURS:
            with self.subTest(neighbour=line[:40]): self.assertIn(line, readme)
        flat = ' '.join(readme.split())
        for sentence in HAZARD_SENTENCES:
            with self.subTest(hazard=sentence[:40]): self.assertIn(' '.join(sentence.split()), flat)

if __name__ == '__main__': unittest.main()

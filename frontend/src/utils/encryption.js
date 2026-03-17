import CryptoJS from 'crypto-js';

// MUST MATCH THE BACKEND KEY AND IV STRINGS EXACTLY!
const SECRET_KEY = CryptoJS.enc.Utf8.parse("01234567891234567890123456789012");
const INIT_VECTOR = CryptoJS.enc.Utf8.parse("1234567890123456");

export const encryptPayload = (dataObj) => {
  const jsonString = JSON.stringify(dataObj);
  const encrypted = CryptoJS.AES.encrypt(jsonString, SECRET_KEY, {
    iv: INIT_VECTOR,
    mode: CryptoJS.mode.CBC,
    padding: CryptoJS.pad.Pkcs7,
  });
  return encrypted.toString(); // Returns Base64 format string
};

export const decryptPayload = (encryptedBase64Str) => {
  const decrypted = CryptoJS.AES.decrypt(encryptedBase64Str, SECRET_KEY, {
    iv: INIT_VECTOR,
    mode: CryptoJS.mode.CBC,
    padding: CryptoJS.pad.Pkcs7,
  });
  const decryptedString = decrypted.toString(CryptoJS.enc.Utf8);
  return JSON.parse(decryptedString);
};

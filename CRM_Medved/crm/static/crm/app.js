const clientLookupNode = document.getElementById('client-lookup-data');
const existingPhoneInput = document.getElementById('id_existing_client_phone');
const existingNameInput = document.getElementById('existing-client-name');

if (clientLookupNode && existingPhoneInput && existingNameInput) {
  const clients = JSON.parse(clientLookupNode.textContent);
  const clientsByPhone = new Map(clients.map((client) => [client.phone.trim(), client.full_name]));

  const updateClientName = () => {
    const phone = existingPhoneInput.value.trim();
    existingNameInput.value = clientsByPhone.get(phone) || '';
  };

  existingPhoneInput.addEventListener('input', updateClientName);
  existingPhoneInput.addEventListener('change', updateClientName);
  updateClientName();
}
